from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# User Models
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    fullName: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    fullName: str
    role: str

# Category Models
class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None
    icon: str = "category"
    color: str = "#2196F3"

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None

class CategoryResponse(BaseModel):
    id: str
    _id: str
    name: str
    description: Optional[str]
    icon: str
    color: str
    isActive: bool
    createdAt: str
    updatedAt: str

# Product Models
class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    category: str
    price: float
    cost: float
    stock: int = 0
    minStock: int = 5
    sku: str
    barcode: Optional[str] = None
    unit: str = "dona"
    imageUrl: Optional[str] = None
    status: str = "active"

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    cost: Optional[float] = None
    stock: Optional[int] = None
    minStock: Optional[int] = None
    sku: Optional[str] = None
    barcode: Optional[str] = None
    unit: Optional[str] = None
    imageUrl: Optional[str] = None
    status: Optional[str] = None

class ProductResponse(BaseModel):
    id: str
    _id: str
    name: str
    description: Optional[str]
    categoryId: str
    price: float
    cost: float
    stock: int
    minStock: int
    sku: str
    barcode: Optional[str]
    unit: str
    imageUrl: Optional[str]
    status: str
    createdAt: str
    updatedAt: str

# Order Models
class OrderItemCreate(BaseModel):
    product: str
    productName: str
    quantity: int
    price: float
    subtotal: float

class OrderCreate(BaseModel):
    customerName: str
    customerPhone: Optional[str] = None
    items: List[OrderItemCreate]
    totalAmount: float
    discount: float = 0
    finalAmount: float
    status: str = "pending"
    paymentMethod: str = "Naqd"
    notes: Optional[str] = None

class OrderUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None

class OrderItemResponse(BaseModel):
    id: str
    _id: str
    orderId: str
    productId: str
    productName: str
    quantity: int
    price: float
    subtotal: float

class OrderResponse(BaseModel):
    id: str
    _id: str
    orderNumber: str
    customerName: str
    customerPhone: Optional[str]
    totalAmount: float
    discount: float
    finalAmount: float
    status: str
    paymentMethod: str
    notes: Optional[str]
    createdAt: str
    updatedAt: str
    items: List[OrderItemResponse] = []

# Response Models
class SuccessResponse(BaseModel):
    status: str = "success"
    data: dict

class ErrorResponse(BaseModel):
    status: str = "error"
    message: str