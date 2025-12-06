from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import secrets
from typing import Optional, List

from database import get_db
from models import *
from auth import hash_password, verify_password, create_access_token, get_current_user

app = FastAPI(title="Omborxona API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health Check
@app.get("/api/health")
def health_check():
    return {
        "status": "success",
        "message": "Omborxona API is running with SQLite (FastAPI)",
        "database": "SQLite",
        "timestamp": datetime.now().isoformat()
    }

# ============== AUTH ROUTES ==============

@app.post("/api/auth/register")
def register(user: UserCreate):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = ? OR email = ?", (user.username, user.email))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="User already exists")
        
        # Create user
        user_id = f"user_{secrets.token_hex(4)}"
        hashed_pwd = hash_password(user.password)
        now = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO users (id, username, email, password, fullName, role, createdAt, updatedAt)
            VALUES (?, ?, ?, ?, ?, 'user', ?, ?)
        """, (user_id, user.username, user.email, hashed_pwd, user.fullName, now, now))
        
        conn.commit()
        
        token = create_access_token({"id": user_id})
        
        return {
            "status": "success",
            "data": {
                "user": {
                    "id": user_id,
                    "username": user.username,
                    "email": user.email,
                    "fullName": user.fullName,
                    "role": "user"
                },
                "token": token
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/auth/login")
def login(user: UserLogin):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM users WHERE username = ?", (user.username,))
        db_user = cursor.fetchone()
        
        if not db_user or not verify_password(user.password, db_user["password"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        token = create_access_token({"id": db_user["id"]})
        
        return {
            "status": "success",
            "data": {
                "user": {
                    "id": db_user["id"],
                    "username": db_user["username"],
                    "email": db_user["email"],
                    "fullName": db_user["fullName"],
                    "role": db_user["role"]
                },
                "token": token
            }
        }
    finally:
        conn.close()

@app.get("/api/auth/me")
def get_me(current_user: dict = Depends(get_current_user)):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT id, username, email, fullName, role FROM users WHERE id = ?", (current_user["id"],))
        user = cursor.fetchone()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "status": "success",
            "data": {
                "user": dict(user)
            }
        }
    finally:
        conn.close()

# ============== CATEGORY ROUTES ==============

@app.get("/api/categories")
def get_categories():
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM categories WHERE isActive = 1 ORDER BY name ASC")
        categories = cursor.fetchall()
        
        return {
            "status": "success",
            "data": {
                "categories": [
                    {**dict(cat), "_id": cat["id"], "isActive": bool(cat["isActive"])}
                    for cat in categories
                ]
            }
        }
    finally:
        conn.close()

@app.get("/api/categories/{category_id}")
def get_category(category_id: str):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM categories WHERE id = ?", (category_id,))
        category = cursor.fetchone()
        
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        
        return {
            "status": "success",
            "data": {
                "category": {**dict(category), "_id": category["id"], "isActive": bool(category["isActive"])}
            }
        }
    finally:
        conn.close()

@app.post("/api/categories")
def create_category(category: CategoryCreate):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cat_id = f"cat_{secrets.token_hex(4)}"
        now = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO categories (id, name, description, icon, color, createdAt, updatedAt)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (cat_id, category.name, category.description, category.icon, category.color, now, now))
        
        conn.commit()
        
        cursor.execute("SELECT * FROM categories WHERE id = ?", (cat_id,))
        new_cat = cursor.fetchone()
        
        return {
            "status": "success",
            "data": {
                "category": {**dict(new_cat), "_id": new_cat["id"]}
            }
        }
    finally:
        conn.close()

@app.put("/api/categories/{category_id}")
def update_category(category_id: str, category: CategoryUpdate):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        now = datetime.now().isoformat()
        updates = category.dict(exclude_unset=True)
        
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        set_clause = ", ".join([f"{key} = ?" for key in updates.keys()])
        values = list(updates.values()) + [now, category_id]
        
        cursor.execute(f"UPDATE categories SET {set_clause}, updatedAt = ? WHERE id = ?", values)
        conn.commit()
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Category not found")
        
        cursor.execute("SELECT * FROM categories WHERE id = ?", (category_id,))
        updated_cat = cursor.fetchone()
        
        return {
            "status": "success",
            "data": {
                "category": {**dict(updated_cat), "_id": updated_cat["id"]}
            }
        }
    finally:
        conn.close()

@app.delete("/api/categories/{category_id}")
def delete_category(category_id: str):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        conn.commit()
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Category not found")
        
        return {
            "status": "success",
            "message": "Category deleted"
        }
    finally:
        conn.close()

# ============== PRODUCT ROUTES ==============

@app.get("/api/products")
def get_products(
    search: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    page: int = 1,
    limit: int = 50
):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        query = """
            SELECT p.*, c.name as categoryName, c.icon as categoryIcon, c.color as categoryColor 
            FROM products p 
            LEFT JOIN categories c ON p.categoryId = c.id 
            WHERE 1=1
        """
        params = []
        
        if search:
            query += " AND (p.name LIKE ? OR p.sku LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        
        if category:
            query += " AND p.categoryId = ?"
            params.append(category)
        
        if status:
            query += " AND p.status = ?"
            params.append(status)
        
        query += " ORDER BY p.createdAt DESC"
        
        offset = (page - 1) * limit
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        products = cursor.fetchall()
        
        # Get total count
        count_query = "SELECT COUNT(*) as total FROM products p WHERE 1=1"
        count_params = []
        
        if search:
            count_query += " AND (p.name LIKE ? OR p.sku LIKE ?)"
            count_params.extend([f"%{search}%", f"%{search}%"])
        
        if category:
            count_query += " AND p.categoryId = ?"
            count_params.append(category)
        
        if status:
            count_query += " AND p.status = ?"
            count_params.append(status)
        
        cursor.execute(count_query, count_params)
        total = cursor.fetchone()["total"]
        
        return {
            "status": "success",
            "data": {
                "products": [
                    {
                        **dict(prod),
                        "_id": prod["id"],
                        "category": {
                            "_id": prod["categoryId"],
                            "name": prod["categoryName"],
                            "icon": prod["categoryIcon"],
                            "color": prod["categoryColor"]
                        }
                    }
                    for prod in products
                ],
                "totalPages": (total + limit - 1) // limit,
                "currentPage": page,
                "total": total
            }
        }
    finally:
        conn.close()

@app.get("/api/products/stats/dashboard")
def get_product_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT COUNT(*) as count FROM products")
        total_products = cursor.fetchone()["count"]
        
        cursor.execute("SELECT COUNT(*) as count FROM products WHERE stock <= minStock AND stock > 0")
        low_stock = cursor.fetchone()["count"]
        
        cursor.execute("SELECT COUNT(*) as count FROM products WHERE stock = 0")
        out_of_stock = cursor.fetchone()["count"]
        
        cursor.execute("SELECT cost, stock FROM products")
        products = cursor.fetchall()
        total_value = sum(p["cost"] * p["stock"] for p in products)
        
        return {
            "status": "success",
            "data": {
                "totalProducts": total_products,
                "lowStock": low_stock,
                "outOfStock": out_of_stock,
                "totalValue": total_value
            }
        }
    finally:
        conn.close()

@app.get("/api/products/{product_id}")
def get_product(product_id: str):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT p.*, c.name as categoryName, c.icon as categoryIcon, c.color as categoryColor 
            FROM products p 
            LEFT JOIN categories c ON p.categoryId = c.id 
            WHERE p.id = ?
        """, (product_id,))
        
        product = cursor.fetchone()
        
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        return {
            "status": "success",
            "data": {
                "product": {
                    **dict(product),
                    "_id": product["id"],
                    "category": {
                        "_id": product["categoryId"],
                        "name": product["categoryName"],
                        "icon": product["categoryIcon"],
                        "color": product["categoryColor"]
                    }
                }
            }
        }
    finally:
        conn.close()

@app.post("/api/products")
def create_product(product: ProductCreate):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        prod_id = f"prod_{secrets.token_hex(4)}"
        now = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO products 
            (id, name, description, categoryId, price, cost, stock, minStock, sku, barcode, unit, imageUrl, status, createdAt, updatedAt)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            prod_id, product.name, product.description, product.category, product.price, product.cost,
            product.stock, product.minStock, product.sku, product.barcode, product.unit,
            product.imageUrl, product.status, now, now
        ))
        
        conn.commit()
        
        cursor.execute("""
            SELECT p.*, c.name as categoryName, c.icon as categoryIcon, c.color as categoryColor 
            FROM products p 
            LEFT JOIN categories c ON p.categoryId = c.id 
            WHERE p.id = ?
        """, (prod_id,))
        
        new_prod = cursor.fetchone()
        
        return {
            "status": "success",
            "data": {
                "product": {**dict(new_prod), "_id": new_prod["id"]}
            }
        }
    finally:
        conn.close()

@app.put("/api/products/{product_id}")
def update_product(product_id: str, product: ProductUpdate):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        now = datetime.now().isoformat()
        updates = product.dict(exclude_unset=True)
        
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        # Map 'category' to 'categoryId'
        if 'category' in updates:
            updates['categoryId'] = updates.pop('category')
        
        set_clause = ", ".join([f"{key} = ?" for key in updates.keys()])
        values = list(updates.values()) + [now, product_id]
        
        cursor.execute(f"UPDATE products SET {set_clause}, updatedAt = ? WHERE id = ?", values)
        conn.commit()
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product not found")
        
        cursor.execute("""
            SELECT p.*, c.name as categoryName, c.icon as categoryIcon, c.color as categoryColor 
            FROM products p 
            LEFT JOIN categories c ON p.categoryId = c.id 
            WHERE p.id = ?
        """, (product_id,))
        
        updated_prod = cursor.fetchone()
        
        return {
            "status": "success",
            "data": {
                "product": {**dict(updated_prod), "_id": updated_prod["id"]}
            }
        }
    finally:
        conn.close()

@app.delete("/api/products/{product_id}")
def delete_product(product_id: str):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product not found")
        
        return {
            "status": "success",
            "message": "Product deleted"
        }
    finally:
        conn.close()

# ============== ORDER ROUTES ==============

@app.get("/api/orders")
def get_orders(status: Optional[str] = None, page: int = 1, limit: int = 50):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        query = "SELECT * FROM orders WHERE 1=1"
        params = []
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY createdAt DESC"
        
        offset = (page - 1) * limit
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        orders = cursor.fetchall()
        
        # Get items for each order
        orders_with_items = []
        for order in orders:
            cursor.execute("SELECT * FROM order_items WHERE orderId = ?", (order["id"],))
            items = cursor.fetchall()
            orders_with_items.append({
                **dict(order),
                "_id": order["id"],
                "items": [{**dict(item), "_id": item["id"]} for item in items]
            })
        
        # Get total count
        count_query = "SELECT COUNT(*) as total FROM orders WHERE 1=1"
        count_params = []
        
        if status:
            count_query += " AND status = ?"
            count_params.append(status)
        
        cursor.execute(count_query, count_params)
        total = cursor.fetchone()["total"]
        
        return {
            "status": "success",
            "data": {
                "orders": orders_with_items,
                "totalPages": (total + limit - 1) // limit,
                "currentPage": page,
                "total": total
            }
        }
    finally:
        conn.close()

@app.get("/api/orders/stats/dashboard")
def get_order_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT COUNT(*) as count FROM orders")
        total_orders = cursor.fetchone()["count"]
        
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'pending'")
        pending_orders = cursor.fetchone()["count"]
        
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'completed'")
        completed_orders = cursor.fetchone()["count"]
        
        cursor.execute("SELECT finalAmount FROM orders WHERE status != 'cancelled'")
        orders = cursor.fetchall()
        total_revenue = sum(o["finalAmount"] for o in orders)
        
        return {
            "status": "success",
            "data": {
                "totalOrders": total_orders,
                "pendingOrders": pending_orders,
                "completedOrders": completed_orders,
                "totalRevenue": total_revenue,
                "monthlyRevenue": []
            }
        }
    finally:
        conn.close()

@app.get("/api/orders/{order_id}")
def get_order(order_id: str):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        
        cursor.execute("SELECT * FROM order_items WHERE orderId = ?", (order_id,))
        items = cursor.fetchall()
        
        return {
            "status": "success",
            "data": {
                "order": {
                    **dict(order),
                    "_id": order["id"],
                    "items": [{**dict(item), "_id": item["id"]} for item in items]
                }
            }
        }
    finally:
        conn.close()

@app.post("/api/orders")
def create_order(order: OrderCreate):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        if not order.items:
            raise HTTPException(status_code=400, detail="Order must have at least one item")
        
        # Check stock and update
        for item in order.items:
            cursor.execute("SELECT stock FROM products WHERE id = ?", (item.product,))
            product = cursor.fetchone()
            
            if not product:
                raise HTTPException(status_code=404, detail=f"Product {item.product} not found")
            
            if product["stock"] < item.quantity:
                raise HTTPException(status_code=400, detail="Insufficient stock")
            
            cursor.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (item.quantity, item.product))
        
        # Create order
        order_id = f"order_{secrets.token_hex(4)}"
        cursor.execute("SELECT COUNT(*) as count FROM orders")
        order_count = cursor.fetchone()["count"]
        order_number = f"ORD-{str(order_count + 1).zfill(6)}"
        now = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO orders 
            (id, orderNumber, customerName, customerPhone, totalAmount, discount, finalAmount, status, paymentMethod, notes, createdAt, updatedAt)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            order_id, order_number, order.customerName, order.customerPhone, order.totalAmount,
            order.discount, order.finalAmount, order.status, order.paymentMethod, order.notes, now, now
        ))
        
        # Create order items
        for item in order.items:
            item_id = f"item_{secrets.token_hex(4)}"
            cursor.execute("""
                INSERT INTO order_items (id, orderId, productId, productName, quantity, price, subtotal)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (item_id, order_id, item.product, item.productName, item.quantity, item.price, item.subtotal))
        
        conn.commit()
        
        # Get created order
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        new_order = cursor.fetchone()
        
        cursor.execute("SELECT * FROM order_items WHERE orderId = ?", (order_id,))
        items = cursor.fetchall()
        
        return {
            "status": "success",
            "data": {
                "order": {
                    **dict(new_order),
                    "_id": new_order["id"],
                    "items": [{**dict(item), "_id": item["id"]} for item in items]
                }
            }
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.put("/api/orders/{order_id}")
def update_order(order_id: str, order: OrderUpdate):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        now = datetime.now().isoformat()
        updates = order.dict(exclude_unset=True)
        
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        set_clause = ", ".join([f"{key} = ?" for key in updates.keys()])
        values = list(updates.values()) + [now, order_id]
        
        cursor.execute(f"UPDATE orders SET {set_clause}, updatedAt = ? WHERE id = ?", values)
        conn.commit()
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Order not found")
        
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        updated_order = cursor.fetchone()
        
        cursor.execute("SELECT * FROM order_items WHERE orderId = ?", (order_id,))
        items = cursor.fetchall()
        
        return {
            "status": "success",
            "data": {
                "order": {
                    **dict(updated_order),
                    "_id": updated_order["id"],
                    "items": [{**dict(item), "_id": item["id"]} for item in items]
                }
            }
        }
    finally:
        conn.close()

@app.delete("/api/orders/{order_id}")
def cancel_order(order_id: str):
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        
        # Restore stock
        cursor.execute("SELECT * FROM order_items WHERE orderId = ?", (order_id,))
        items = cursor.fetchall()
        
        for item in items:
            cursor.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (item["quantity"], item["productId"]))
        
        # Update order status
        now = datetime.now().isoformat()
        cursor.execute("UPDATE orders SET status = 'cancelled', updatedAt = ? WHERE id = ?", (now, order_id))
        
        conn.commit()
        
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        updated_order = cursor.fetchone()
        
        return {
            "status": "success",
            "message": "Order cancelled",
            "data": {
                "order": {**dict(updated_order), "_id": updated_order["id"]}
            }
        }
    finally:
        conn.close()

# def main():
#     uvicorn.run(app, host='localhost', port=8000)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)