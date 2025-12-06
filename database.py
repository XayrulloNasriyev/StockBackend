import sqlite3
from datetime import datetime
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

DATABASE_PATH = "omborxona.db"

def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON")
    
    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            fullName TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            isActive INTEGER DEFAULT 1,
            createdAt TEXT NOT NULL,
            updatedAt TEXT NOT NULL
        )
    """)
    
    # Categories table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id TEXT PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            icon TEXT DEFAULT 'category',
            color TEXT DEFAULT '#2196F3',
            isActive INTEGER DEFAULT 1,
            createdAt TEXT NOT NULL,
            updatedAt TEXT NOT NULL
        )
    """)
    
    # Products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            categoryId TEXT NOT NULL,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0,
            minStock INTEGER DEFAULT 5,
            sku TEXT UNIQUE NOT NULL,
            barcode TEXT,
            unit TEXT DEFAULT 'dona',
            imageUrl TEXT,
            status TEXT DEFAULT 'active',
            createdAt TEXT NOT NULL,
            updatedAt TEXT NOT NULL,
            FOREIGN KEY (categoryId) REFERENCES categories(id)
        )
    """)
    
    # Orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            orderNumber TEXT UNIQUE NOT NULL,
            customerId TEXT,
            customerName TEXT NOT NULL,
            customerPhone TEXT,
            totalAmount REAL NOT NULL,
            discount REAL DEFAULT 0,
            finalAmount REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            paymentMethod TEXT DEFAULT 'Naqd',
            notes TEXT,
            createdBy TEXT,
            createdAt TEXT NOT NULL,
            updatedAt TEXT NOT NULL,
            FOREIGN KEY (customerId) REFERENCES users(id),
            FOREIGN KEY (createdBy) REFERENCES users(id)
        )
    """)
    
    # Order items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id TEXT PRIMARY KEY,
            orderId TEXT NOT NULL,
            productId TEXT NOT NULL,
            productName TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (orderId) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (productId) REFERENCES products(id)
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_category ON products(categoryId)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_sku ON products(sku)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customerId)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(orderId)")
    
    conn.commit()
    
    # Seed default data
    seed_data(conn, cursor)
    
    conn.close()
    print("✅ Database initialized successfully")

def seed_data(conn, cursor):
    # Check if admin exists
    cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if not cursor.fetchone():
        hashed_password = pwd_context.hash("admin123")
        now = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO users (id, username, email, password, fullName, role, createdAt, updatedAt)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, ("user_admin", "admin", "admin@omborxona.uz", hashed_password, "Administrator", "admin", now, now))
        print("✅ Admin user created (username: admin, password: admin123)")
    
    # Check if categories exist
    cursor.execute("SELECT COUNT(*) as count FROM categories")
    if cursor.fetchone()[0] == 0:
        now = datetime.now().isoformat()
        categories = [
            ("cat_1", "Divan va Divanlar", "Turli xil divanlar va yumshoq mebellar", "weekend", "#1976D2"),
            ("cat_2", "Stol va Stollar", "Oshxona va ish stollari", "table_restaurant", "#388E3C"),
            ("cat_3", "Shkaflar", "Kiyim va kitob shkaflari", "door_sliding", "#F57C00"),
            ("cat_4", "Karavotlar", "Yotoq xonasi uchun karavotlar", "bed", "#7B1FA2")
        ]
        
        for cat in categories:
            cursor.execute("""
                INSERT INTO categories (id, name, description, icon, color, createdAt, updatedAt)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (*cat, now, now))
        
        print("✅ Default categories created")
        
        # Add sample products
        products = [
            ("prod_1", "Premium Divan 'Comfort'", "Zamonaviy dizayndagi 3 kishilik yumshoq divan", "cat_1", 4500000, 3200000, 15, 3, "DIV-001", "1234567890123", "dona"),
            ("prod_2", "Oshxona Stoli 'Classic'", "Yog'ochdan yasalgan 6 kishilik oshxona stoli", "cat_2", 2800000, 2000000, 8, 2, "STL-001", None, "dona"),
            ("prod_3", "Shkaf 'Modern'", "4 eshikli keng shkaf", "cat_3", 3500000, 2500000, 5, 2, "SHK-001", None, "dona"),
            ("prod_4", "Karavot 'Lux'", "2 kishilik yumshoq karavot", "cat_4", 5000000, 3800000, 6, 2, "KAR-001", None, "dona")
        ]
        
        for prod in products:
            cursor.execute("""
                INSERT INTO products (id, name, description, categoryId, price, cost, stock, minStock, sku, barcode, unit, status, createdAt, updatedAt)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """, (*prod, now, now))
        
        print("✅ Sample products created")
    
    conn.commit()

# Initialize database on import
init_database()