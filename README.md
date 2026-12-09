# Sistem Stok & Penjualan Toko Sepatu — FastAPI + MySQL & Frontend

Final Project UAS — Integrasi Sistem (Backend FastAPI + JWT Authentication + MySQL via Laragon + Frontend Dashboard Toko Sepatu).

---

## 🛠️ Tech Stack

- **Backend**: FastAPI, Uvicorn, python-jose (JWT HS256), passlib (bcrypt), PyMySQL.
- **Database**: MySQL / MariaDB (via Laragon / phpMyAdmin, database: `sepatu_db`).
- **Frontend**: Single-page dashboard HTML + CSS + Vanilla JS (disajikan langsung oleh FastAPI).

---

## 🚀 Panduan Instalasi & Menjalankan

### 1. Prasyarat
- **Python** (versi 3.9+)
- **Laragon** (untuk menjalankan Apache & MySQL / phpMyAdmin)

### 2. Clone / Buka Repository
```bash
cd JWT-AGUNGTRIUTOMO
```

### 3. Install Dependencies Python
```bash
pip install fastapi uvicorn "python-jose[cryptography]" "passlib[bcrypt]" pymysql bcrypt
```

### 4. Setup Database (`sepatu_db`)
1. Buka aplikasi **Laragon**, lalu klik **Start All**.
2. Buka browser dan akses **[http://localhost/phpmyadmin](http://localhost/phpmyadmin)**.
3. Buat database baru dengan nama **`sepatu_db`**.

### 5. Konfigurasi Database di Backend
Pastikan konfigurasi di `API - FAST-API/main.py`:
```python
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = ""
DB_NAME = "sepatu_db"
```

### 6. Jalankan Server FastAPI
```bash
cd "API - FAST-API"
python -m uvicorn main:app --reload --port 8000
```

### 7. Akses Aplikasi & Dokumentasi
- **Frontend Dashboard Toko Sepatu**: [http://127.0.0.1:8000/frontend](http://127.0.0.1:8000/frontend)
- **Interactive Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 👤 Akun Default & Registrasi

- **Username**: `admin`
- **Password**: `agung123`

---

## 📡 Daftar Endpoint API (Swagger & JWT)

| Method | Endpoint | Keterangan | Auth Required |
|---|---|---|---|
| POST | `/login` | Login user, mengembalikan token JWT | ❌ |
| POST | `/register` | Mendaftarkan user/kasir baru | ❌ |
| GET | `/me` | Cek info user yang sedang login | ✅ (Bearer Token) |
| GET | `/products` | Mendapatkan daftar stok sepatu di database | ✅ (Bearer Token) |
| POST | `/products` | Menambah model/stok sepatu baru | ✅ (Bearer Token) |
| PUT | `/products/{id}` | Mengupdate data & stok sepatu | ✅ (Bearer Token) |
| DELETE | `/products/{id}` | Menghapus sepatu dari database | ✅ (Bearer Token) |
| POST | `/sales` | Kasir penjualan (otomatis mengurangi/menghilangkan stok di database) | ✅ (Bearer Token) |
| GET | `/sales` | Mendapatkan riwayat penjualan toko | ✅ (Bearer Token) |
| GET | `/sales/summary` | Ringkasan total omset, sepatu terjual, dan sisa stok | ✅ (Bearer Token) |

---

## 💡 Fitur Utama Toko Sepatu
- **Stok Barang Jadi Tersimpan di Database**: Data sepatu (merek, model, size, harga, stok) dikelola secara real-time.
- **Stok Berkurang Saat Laku Terjual**: Setiap transaksi penjualan (`POST /sales`) akan mengurangi jumlah stok di database secara otomatis. Validasi stok mencegah pembelian jika stok habis/kurang.
- **Dashboard Kasir & Manajemen Stok**: Antarmuka web modern untuk kasir melakukan penjualan dan admin mengelola inventaris sepatu.
