import pymysql
import pymysql.cursors
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.responses import FileResponse

app = FastAPI(
    title="Sistem Stok & Penjualan Toko Sepatu + JWT",
    version="2.1.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# JWT CONFIGURATION
SECRET_KEY = "rahasia_super_aman_ganti_dengan_key_acak"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# PASSWORD HASH
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

# HTTP BEARER
security = HTTPBearer()

# DATABASE CONFIG
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = ""
DB_NAME = "sepatu_db"

class DBConn:
    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=None):
        cur = self.conn.cursor(pymysql.cursors.DictCursor)
        cur.execute(sql, params or ())
        return cur

    def commit(self):
        self.conn.commit()

    def close(self):
        self.conn.close()

def get_db():
    return DBConn(
        pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
        )
    )

hashed_admin = pwd_context.hash("agung123")

def init_db():
    conn = get_db()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "username VARCHAR(50) PRIMARY KEY, "
        "hashed_password VARCHAR(255) NOT NULL, "
        "role VARCHAR(20) NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS products ("
        "id INT AUTO_INCREMENT PRIMARY KEY, "
        "name VARCHAR(100) NOT NULL, "
        "brand VARCHAR(50) NOT NULL, "
        "size INT NOT NULL, "
        "price FLOAT NOT NULL, "
        "stock INT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS sales ("
        "id INT AUTO_INCREMENT PRIMARY KEY, "
        "username VARCHAR(50) NOT NULL, "
        "product_id INT NOT NULL, "
        "quantity INT NOT NULL, "
        "total_price FLOAT NOT NULL, "
        "sale_date DATE NULL, "
        "description TEXT)"
    )
    conn.execute(
        "INSERT IGNORE INTO users (username, hashed_password, role) VALUES (%s, %s, %s)",
        ("admin", hashed_admin, "admin"),
    )
    # Seed sample shoe products if table is empty
    existing = conn.execute("SELECT COUNT(*) as cnt FROM products").fetchone()
    if existing["cnt"] == 0:
        samples = [
            ("Nike Air Force 1", "Nike", 42, 1250000, 12),
            ("Adidas Ultraboost", "Adidas", 41, 1800000, 8),
            ("Converse Chuck Taylor", "Converse", 40, 750000, 20),
            ("Vans Old Skool", "Vans", 43, 850000, 15),
            ("New Balance 530", "New Balance", 41, 1400000, 10),
            ("Formal Oxford Leather", "Buccheri", 42, 950000, 6),
        ]
        for p in samples:
            conn.execute(
                "INSERT INTO products (name, brand, size, price, stock) VALUES (%s, %s, %s, %s, %s)",
                p
            )
    conn.commit()
    conn.close()

init_db()

# PYDANTIC MODELS
class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    role: Optional[str] = "user"

class Product(BaseModel):
    name: str
    brand: str
    size: int
    price: float
    stock: int

class Sale(BaseModel):
    product_id: int
    quantity: int
    sale_date: Optional[str] = None
    description: Optional[str] = None

# AUTH HELPERS
def get_user(username: str):
    conn = get_db()
    user = conn.execute(
        "SELECT username, hashed_password, role FROM users WHERE username = %s",
        (username,),
    ).fetchone()
    conn.close()
    return user

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(plain, hashed)
    except Exception:
        return False

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid atau telah kedaluwarsa.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        role = payload.get("role")
        if not username or not role:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user(username)
    if not user:
        raise credentials_exception
    return user

# ROUTES
@app.get("/")
async def root():
    return {
        "message": "Sistem Stok & Penjualan Toko Sepatu API is running",
        "authentication": "JWT"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/register")
async def register(request: RegisterRequest):
    conn = get_db()
    existing = conn.execute("SELECT username FROM users WHERE username = %s", (request.username,)).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=400, detail="Username sudah terdaftar")
    hashed_pwd = pwd_context.hash(request.password)
    conn.execute(
        "INSERT INTO users (username, hashed_password, role) VALUES (%s, %s, %s)",
        (request.username, hashed_pwd, request.role)
    )
    conn.commit()
    conn.close()
    return {"message": f"User {request.username} berhasil didaftarkan"}

@app.post("/login")
async def login(request: LoginRequest):
    user = get_user(request.username)
    if not user or not verify_password(request.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Username atau password salah")
    token = create_access_token({"sub": user["username"], "role": user["role"]})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {"username": current_user["username"], "role": current_user["role"]}

# PRODUCTS (STOK SEPATU) CRUD
@app.get("/products")
async def get_products(current_user: dict = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()
    return {"products": rows}

@app.post("/products")
async def create_product(product: Product, current_user: dict = Depends(get_current_user)):
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO products (name, brand, size, price, stock) VALUES (%s, %s, %s, %s, %s)",
        (product.name, product.brand, product.size, product.price, product.stock)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"message": "Data sepatu berhasil ditambahkan", "id": new_id}

@app.put("/products/{product_id}")
async def update_product(product_id: int, product: Product, current_user: dict = Depends(get_current_user)):
    conn = get_db()
    existing = conn.execute("SELECT * FROM products WHERE id = %s", (product_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Sepatu tidak ditemukan")
    conn.execute(
        "UPDATE products SET name = %s, brand = %s, size = %s, price = %s, stock = %s WHERE id = %s",
        (product.name, product.brand, product.size, product.price, product.stock, product_id)
    )
    conn.commit()
    conn.close()
    return {"message": "Data sepatu berhasil diupdate"}

@app.delete("/products/{product_id}")
async def delete_product(product_id: int, current_user: dict = Depends(get_current_user)):
    conn = get_db()
    existing = conn.execute("SELECT * FROM products WHERE id = %s", (product_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Sepatu tidak ditemukan")
    conn.execute("DELETE FROM products WHERE id = %s", (product_id,))
    conn.commit()
    conn.close()
    return {"message": "Sepatu berhasil dihapus"}

# SALES & STOCK REDUCTION (PENJUALAN & STOK BERKURANG)
@app.post("/sales")
async def create_sale(sale: Sale, current_user: dict = Depends(get_current_user)):
    conn = get_db()
    prod = conn.execute("SELECT * FROM products WHERE id = %s", (sale.product_id,)).fetchone()
    if not prod:
        conn.close()
        raise HTTPException(status_code=404, detail="Sepatu tidak ditemukan")
    
    if sale.quantity <= 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Jumlah pembelian harus lebih dari 0")
        
    if prod["stock"] < sale.quantity:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Stok sepatu tidak cukup! Stok tersisa di database: {prod['stock']} pasang")
    
    new_stock = prod["stock"] - sale.quantity
    total_price = prod["price"] * sale.quantity
    sale_date = sale.sale_date or datetime.now().strftime("%Y-%m-%d")
    
    # Update / Reduce product stock in database (Stok menghilang/berkurang saat laku terjual)
    conn.execute("UPDATE products SET stock = %s WHERE id = %s", (new_stock, sale.product_id))
    
    # Record sale
    cursor = conn.execute(
        "INSERT INTO sales (username, product_id, quantity, total_price, sale_date, description) VALUES (%s, %s, %s, %s, %s, %s)",
        (current_user["username"], sale.product_id, sale.quantity, total_price, sale_date, sale.description)
    )
    conn.commit()
    sale_id = cursor.lastrowid
    conn.close()
    
    return {
        "message": "Penjualan berhasil dicatat dan stok sepatu di database telah dikurangi/dihilangkan.",
        "sale_id": sale_id,
        "product_name": f"{prod['brand']} {prod['name']} (Size {prod['size']})",
        "quantity_sold": sale.quantity,
        "remaining_stock": new_stock,
        "total_price": total_price
    }

@app.get("/sales")
async def get_sales(current_user: dict = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute(
        "SELECT s.*, p.name, p.brand, p.size FROM sales s JOIN products p ON s.product_id = p.id ORDER BY s.id DESC"
    ).fetchall()
    conn.close()
    sales_list = [
        {
            "id": r["id"],
            "username": r["username"],
            "product_name": f"{r['brand']} {r['name']} (Size {r['size']})",
            "quantity": r["quantity"],
            "total_price": r["total_price"],
            "date": str(r["sale_date"]) if r["sale_date"] else None,
            "description": r["description"]
        }
        for r in rows
    ]
    return {"sales": sales_list}

@app.get("/sales/summary")
async def get_sales_summary(current_user: dict = Depends(get_current_user)):
    conn = get_db()
    sales = conn.execute("SELECT * FROM sales").fetchall()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    total_revenue = sum(s["total_price"] for s in sales)
    total_items_sold = sum(s["quantity"] for s in sales)
    total_stock_available = sum(p["stock"] for p in products)
    return {
        "total_revenue": total_revenue,
        "total_items_sold": total_items_sold,
        "total_stock_available": total_stock_available,
        "total_products": len(products)
    }

# FRONTEND STATIC
@app.get("/frontend")
async def frontend():
    return FileResponse(path="static/index.html", media_type="text/html")
