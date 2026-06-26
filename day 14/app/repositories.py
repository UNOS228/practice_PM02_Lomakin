
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from app.models import Product, WarehouseOperation, Reservation, OperationType
from app.exceptions import ProductNotFoundError, ReservationNotFoundError


# ==================== АБСТРАКТНЫЕ ИНТЕРФЕЙСЫ ====================

class ProductRepository(ABC):
    """Репозиторий для работы с товарами"""
    
    @abstractmethod
    def create(self, product: Product) -> Product:
        """Создать товар"""
        pass
    
    @abstractmethod
    def get_by_id(self, product_id: int) -> Optional[Product]:
        """Получить товар по ID"""
        pass
    
    @abstractmethod
    def get_by_sku(self, sku: str) -> Optional[Product]:
        """Получить товар по артикулу"""
        pass
    
    @abstractmethod
    def get_all(self, skip: int = 0, limit: int = 100) -> List[Product]:
        """Получить все товары с пагинацией"""
        pass
    
    @abstractmethod
    def update(self, product: Product) -> Product:
        """Обновить товар"""
        pass
    
    @abstractmethod
    def delete(self, product_id: int) -> bool:
        """Удалить товар"""
        pass
    
    @abstractmethod
    def search(self, query: str, category: Optional[str] = None) -> List[Product]:
        """Поиск товаров по названию или артикулу"""
        pass
    
    @abstractmethod
    def get_low_stock(self, threshold: int = 5) -> List[Product]:
        """Получить товары с низким остатком"""
        pass


class WarehouseOperationRepository(ABC):
    """Репозиторий для операций на складе"""
    
    @abstractmethod
    def create(self, operation: WarehouseOperation) -> WarehouseOperation:
        """Создать операцию"""
        pass
    
    @abstractmethod
    def get_by_product(self, product_id: int, 
                      operation_type: Optional[OperationType] = None,
                      limit: int = 100) -> List[WarehouseOperation]:
        """Получить операции по товару"""
        pass
    
    @abstractmethod
    def get_by_period(self, start_date: datetime, 
                     end_date: datetime) -> List[WarehouseOperation]:
        """Получить операции за период"""
        pass


class ReservationRepository(ABC):
    """Репозиторий для резервирований"""
    
    @abstractmethod
    def create(self, reservation: Reservation) -> Reservation:
        """Создать резервирование"""
        pass
    
    @abstractmethod
    def get_by_id(self, reservation_id: int) -> Optional[Reservation]:
        """Получить резервирование по ID"""
        pass
    
    @abstractmethod
    def get_by_product(self, product_id: int, active_only: bool = True) -> List[Reservation]:
        """Получить резервирования по товару"""
        pass
    
    @abstractmethod
    def get_by_order(self, order_id: int) -> List[Reservation]:
        """Получить резервирования по заказу"""
        pass
    
    @abstractmethod
    def update(self, reservation: Reservation) -> Reservation:
        """Обновить резервирование"""
        pass
    
    @abstractmethod
    def cancel(self, reservation_id: int) -> bool:
        """Отменить резервирование"""
        pass
    
    @abstractmethod
    def get_expired(self, before: datetime) -> List[Reservation]:
        """Получить истекшие резервирования"""
        pass


# ==================== IN-MEMORY РЕАЛИЗАЦИИ ====================

class InMemoryProductRepository(ProductRepository):
    """In-Memory реализация репозитория товаров"""
    
    def __init__(self):
        self._products: Dict[int, Product] = {}
        self._next_id = 1
        self._sku_index: Dict[str, int] = {}  # Индекс для быстрого поиска по SKU
    
    def create(self, product: Product) -> Product:
        product.id = self._next_id
        self._next_id += 1
        product.created_at = datetime.now()
        product.updated_at = datetime.now()
        self._products[product.id] = product
        self._sku_index[product.sku] = product.id
        return product
    
    def get_by_id(self, product_id: int) -> Optional[Product]:
        return self._products.get(product_id)
    
    def get_by_sku(self, sku: str) -> Optional[Product]:
        product_id = self._sku_index.get(sku.upper())
        if product_id:
            return self._products.get(product_id)
        return None
    
    def get_all(self, skip: int = 0, limit: int = 100) -> List[Product]:
        products = list(self._products.values())
        return products[skip:skip + limit]
    
    def update(self, product: Product) -> Product:
        if product.id not in self._products:
            raise ProductNotFoundError(f"Товар с ID {product.id} не найден")
        product.updated_at = datetime.now()
        self._products[product.id] = product
        self._sku_index[product.sku] = product.id
        return product
    
    def delete(self, product_id: int) -> bool:
        if product_id not in self._products:
            return False
        product = self._products.pop(product_id)
        if product.sku in self._sku_index:
            del self._sku_index[product.sku]
        return True
    
    def search(self, query: str, category: Optional[str] = None) -> List[Product]:
        query = query.lower()
        result = []
        for product in self._products.values():
            if query in product.name.lower() or query in product.sku.lower():
                if category is None or product.category == category:
                    result.append(product)
        return result
    
    def get_low_stock(self, threshold: int = 5) -> List[Product]:
        return [p for p in self._products.values() if p.quantity < threshold]


class InMemoryWarehouseOperationRepository(WarehouseOperationRepository):
    """In-Memory реализация репозитория операций"""
    
    def __init__(self):
        self._operations: Dict[int, WarehouseOperation] = {}
        self._next_id = 1
    
    def create(self, operation: WarehouseOperation) -> WarehouseOperation:
        operation.id = self._next_id
        self._next_id += 1
        operation.created_at = datetime.now()
        self._operations[operation.id] = operation
        return operation
    
    def get_by_product(self, product_id: int, 
                      operation_type: Optional[OperationType] = None,
                      limit: int = 100) -> List[WarehouseOperation]:
        result = [op for op in self._operations.values() 
                 if op.product_id == product_id]
        if operation_type:
            result = [op for op in result if op.operation_type == operation_type]
        return sorted(result, key=lambda x: x.created_at, reverse=True)[:limit]
    
    def get_by_period(self, start_date: datetime, 
                     end_date: datetime) -> List[WarehouseOperation]:
        return [op for op in self._operations.values()
                if start_date <= op.created_at <= end_date]


class InMemoryReservationRepository(ReservationRepository):
    """In-Memory реализация репозитория резервирований"""
    
    def __init__(self):
        self._reservations: Dict[int, Reservation] = {}
        self._next_id = 1
        self._product_index: Dict[int, List[int]] = {}  # Индекс по товарам
    
    def create(self, reservation: Reservation) -> Reservation:
        reservation.id = self._next_id
        self._next_id += 1
        reservation.reserved_at = datetime.now()
        self._reservations[reservation.id] = reservation
        
        if reservation.product_id not in self._product_index:
            self._product_index[reservation.product_id] = []
        self._product_index[reservation.product_id].append(reservation.id)
        return reservation
    
    def get_by_id(self, reservation_id: int) -> Optional[Reservation]:
        return self._reservations.get(reservation_id)
    
    def get_by_product(self, product_id: int, active_only: bool = True) -> List[Reservation]:
        result = []
        for res_id in self._product_index.get(product_id, []):
            res = self._reservations.get(res_id)
            if res and (not active_only or res.is_active):
                result.append(res)
        return result
    
    def get_by_order(self, order_id: int) -> List[Reservation]:
        return [res for res in self._reservations.values() 
                if res.order_id == order_id]
    
    def update(self, reservation: Reservation) -> Reservation:
        if reservation.id not in self._reservations:
            raise ReservationNotFoundError(f"Резервирование с ID {reservation.id} не найдено")
        self._reservations[reservation.id] = reservation
        return reservation
    
    def cancel(self, reservation_id: int) -> bool:
        reservation = self._reservations.get(reservation_id)
        if not reservation:
            return False
        reservation.is_active = False
        self._reservations[reservation_id] = reservation
        return True
    
    def get_expired(self, before: datetime) -> List[Reservation]:
        return [res for res in self._reservations.values()
                if res.is_active and res.expires_at and res.expires_at < before]