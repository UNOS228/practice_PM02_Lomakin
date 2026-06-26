
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from enum import Enum


class OperationType(str, Enum):
    RECEIPT = "receipt"
    SHIPMENT = "shipment"
    RESERVATION = "reservation"
    CANCELLATION = "cancellation"


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    sku: str = Field(..., min_length=1, max_length=50)
    category: str = Field(..., min_length=1, max_length=100)
    quantity: int = Field(..., ge=0)
    min_quantity: int = Field(..., ge=0)
    price: float = Field(..., ge=0)

    @validator('sku')
    def validate_sku(cls, v):
        if not v.isalnum() and not '-' in v:
            raise ValueError('SKU должен содержать только буквы, цифры и дефис')
        return v.upper()


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    min_quantity: Optional[int] = Field(None, ge=0)
    price: Optional[float] = Field(None, ge=0)


class WarehouseOperationCreate(BaseModel):
    product_id: int = Field(..., gt=0)
    operation_type: OperationType
    quantity: int = Field(..., gt=0)
    comment: Optional[str] = Field(None, max_length=500)


class ReservationCreate(BaseModel):
    product_id: int = Field(..., gt=0)
    order_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)
    expires_in_hours: int = Field(24, ge=1, le=168)