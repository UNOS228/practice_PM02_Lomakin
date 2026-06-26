
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field
from enum import Enum


class OperationType(Enum):
    RECEIPT = "receipt"      # Поступление
    SHIPMENT = "shipment"    # Отгрузка
    RESERVATION = "reservation"  # Резервирование
    CANCELLATION = "cancellation"  # Отмена резерва


@dataclass
class Product:
    id: Optional[int] = None
    name: str = ""
    sku: str = ""  # Артикул
    category: str = ""
    quantity: int = 0
    min_quantity: int = 0  # Минимальный остаток для заказа
    price: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class WarehouseOperation:
    id: Optional[int] = None
    product_id: int = 0
    operation_type: OperationType = OperationType.RECEIPT
    quantity: int = 0
    comment: str = ""
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class Reservation:
    id: Optional[int] = None
    product_id: int = 0
    order_id: int = 0
    quantity: int = 0
    reserved_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = None  # Время истечения резерва
    is_active: bool = True


@dataclass
class InventoryLog:
    id: Optional[int] = None
    product_id: int = 0
    old_quantity: int = 0
    new_quantity: int = 0
    operation_id: int = 0
    created_at: datetime = field(default_factory=datetime.now)