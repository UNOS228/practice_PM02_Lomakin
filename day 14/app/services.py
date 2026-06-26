
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging

from app.models import Product, WarehouseOperation, Reservation, OperationType
from app.repositories import (
    ProductRepository, 
    WarehouseOperationRepository,
    ReservationRepository
)
from app.exceptions import (
    ProductNotFoundError,
    InsufficientStockError,
    ReservationNotFoundError,
    ReservationExpiredError,
    ValidationError,
    InvalidOperationError,
    NegativeQuantityError
)
from app.schemas import ProductCreate, ProductUpdate, WarehouseOperationCreate, ReservationCreate


class WarehouseService:
    """Сервис для управления складом"""
    
    def __init__(
        self,
        product_repo: ProductRepository,
        operation_repo: WarehouseOperationRepository,
        reservation_repo: ReservationRepository,
        logger: Optional[logging.Logger] = None
    ):
        self._product_repo = product_repo
        self._operation_repo = operation_repo
        self._reservation_repo = reservation_repo
        self._logger = logger or logging.getLogger(__name__)
    
    def add_product(self, product_data: ProductCreate) -> Product:
        """Добавить новый товар"""
        self._logger.info(f"Добавление товара: {product_data.name} (SKU: {product_data.sku})")
        
        # Проверка на дубликат SKU
        existing = self._product_repo.get_by_sku(product_data.sku)
        if existing:
            raise ValidationError(f"Товар с SKU {product_data.sku} уже существует")
        
        product = Product(
            name=product_data.name,
            sku=product_data.sku,
            category=product_data.category,
            quantity=product_data.quantity,
            min_quantity=product_data.min_quantity,
            price=product_data.price
        )
        
        result = self._product_repo.create(product)
        self._logger.info(f"Товар успешно добавлен: ID {result.id}")
        return result
    
    def update_product(self, product_id: int, product_data: ProductUpdate) -> Product:
        """Обновить данные товара"""
        self._logger.info(f"Обновление товара ID: {product_id}")
        
        product = self._product_repo.get_by_id(product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {product_id} не найден")
        
        if product_data.name is not None:
            product.name = product_data.name
        if product_data.category is not None:
            product.category = product_data.category
        if product_data.min_quantity is not None:
            product.min_quantity = product_data.min_quantity
        if product_data.price is not None:
            product.price = product_data.price
        
        result = self._product_repo.update(product)
        self._logger.info(f"Товар успешно обновлен: ID {result.id}")
        return result
    
    def get_product(self, product_id: int) -> Product:
        """Получить товар по ID"""
        product = self._product_repo.get_by_id(product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {product_id} не найден")
        return product
    
    def get_product_by_sku(self, sku: str) -> Product:
        """Получить товар по артикулу"""
        product = self._product_repo.get_by_sku(sku)
        if not product:
            raise ProductNotFoundError(f"Товар с SKU {sku} не найден")
        return product
    
    def get_all_products(self, skip: int = 0, limit: int = 100) -> List[Product]:
        """Получить все товары"""
        return self._product_repo.get_all(skip, limit)
    
    def search_products(self, query: str, category: Optional[str] = None) -> List[Product]:
        """Поиск товаров"""
        return self._product_repo.search(query, category)
    
    def get_low_stock_products(self, threshold: Optional[int] = None) -> List[Product]:
        """Получить товары с низким остатком"""
        threshold = threshold or 5
        return self._product_repo.get_low_stock(threshold)
    
    def receive_goods(self, operation_data: WarehouseOperationCreate) -> Dict[str, Any]:
        """Приемка товара"""
        self._logger.info(f"Приемка товара: product_id={operation_data.product_id}, quantity={operation_data.quantity}")
        
        product = self._product_repo.get_by_id(operation_data.product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {operation_data.product_id} не найден")
        
        if operation_data.quantity <= 0:
            raise NegativeQuantityError("Количество должно быть положительным")
        
        old_quantity = product.quantity
        product.quantity += operation_data.quantity
        self._product_repo.update(product)
        
        operation = WarehouseOperation(
            product_id=operation_data.product_id,
            operation_type=OperationType.RECEIPT,
            quantity=operation_data.quantity,
            comment=operation_data.comment or ""
        )
        self._operation_repo.create(operation)
        
        self._logger.info(f"Приемка выполнена успешно: новый остаток {product.quantity}")
        
        return {
            "product": product,
            "operation": operation,
            "old_quantity": old_quantity,
            "new_quantity": product.quantity
        }
    
    def ship_goods(self, operation_data: WarehouseOperationCreate) -> Dict[str, Any]:
        """Отгрузка товара"""
        self._logger.info(f"Отгрузка товара: product_id={operation_data.product_id}, quantity={operation_data.quantity}")
        
        product = self._product_repo.get_by_id(operation_data.product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {operation_data.product_id} не найден")
        
        if operation_data.quantity <= 0:
            raise NegativeQuantityError("Количество должно быть положительным")
        
        # Проверка остатков с учетом резервов
        reserved_quantity = self._get_reserved_quantity(product.id)
        available_quantity = product.quantity - reserved_quantity
        
        if available_quantity < operation_data.quantity:
            raise InsufficientStockError(
                f"Недостаточно товара. Доступно: {available_quantity}, запрошено: {operation_data.quantity}"
            )
        
        old_quantity = product.quantity
        product.quantity -= operation_data.quantity
        self._product_repo.update(product)
        
        operation = WarehouseOperation(
            product_id=operation_data.product_id,
            operation_type=OperationType.SHIPMENT,
            quantity=operation_data.quantity,
            comment=operation_data.comment or ""
        )
        self._operation_repo.create(operation)
        
        self._logger.info(f"Отгрузка выполнена успешно: новый остаток {product.quantity}")
        
        return {
            "product": product,
            "operation": operation,
            "old_quantity": old_quantity,
            "new_quantity": product.quantity
        }
    
    def reserve_goods(self, reservation_data: ReservationCreate) -> Reservation:
        """Резервирование товара"""
        self._logger.info(f"Резервирование товара: product_id={reservation_data.product_id}, quantity={reservation_data.quantity}")
        
        product = self._product_repo.get_by_id(reservation_data.product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {reservation_data.product_id} не найден")
        
        if reservation_data.quantity <= 0:
            raise NegativeQuantityError("Количество должно быть положительным")
        
        # Проверка доступности
        reserved_quantity = self._get_reserved_quantity(product.id)
        available_quantity = product.quantity - reserved_quantity
        
        if available_quantity < reservation_data.quantity:
            raise InsufficientStockError(
                f"Недостаточно товара для резерва. Доступно: {available_quantity}, запрошено: {reservation_data.quantity}"
            )
        
        reservation = Reservation(
            product_id=reservation_data.product_id,
            order_id=reservation_data.order_id,
            quantity=reservation_data.quantity,
            expires_at=datetime.now() + timedelta(hours=reservation_data.expires_in_hours)
        )
        
        result = self._reservation_repo.create(reservation)
        
        # Логируем операцию резерва
        operation = WarehouseOperation(
            product_id=reservation_data.product_id,
            operation_type=OperationType.RESERVATION,
            quantity=reservation_data.quantity,
            comment=f"Резерв для заказа {reservation_data.order_id}"
        )
        self._operation_repo.create(operation)
        
        self._logger.info(f"Товар зарезервирован: ID {result.id}, истекает {result.expires_at}")
        return result
    
    def cancel_reservation(self, reservation_id: int) -> bool:
        """Отмена резервирования"""
        self._logger.info(f"Отмена резервирования: {reservation_id}")
        
        reservation = self._reservation_repo.get_by_id(reservation_id)
        if not reservation:
            raise ReservationNotFoundError(f"Резервирование с ID {reservation_id} не найдено")
        
        if not reservation.is_active:
            raise ValidationError("Резервирование уже отменено")
        
        if reservation.expires_at and reservation.expires_at < datetime.now():
            raise ReservationExpiredError("Резервирование истекло")
        
        result = self._reservation_repo.cancel(reservation_id)
        
        # Логируем отмену резерва
        operation = WarehouseOperation(
            product_id=reservation.product_id,
            operation_type=OperationType.CANCELLATION,
            quantity=reservation.quantity,
            comment=f"Отмена резерва для заказа {reservation.order_id}"
        )
        self._operation_repo.create(operation)
        
        self._logger.info(f"Резервирование {reservation_id} отменено")
        return result
    
    def confirm_reservation(self, reservation_id: int) -> Dict[str, Any]:
        """Подтверждение резерва (списание товара)"""
        self._logger.info(f"Подтверждение резервирования: {reservation_id}")
        
        reservation = self._reservation_repo.get_by_id(reservation_id)
        if not reservation:
            raise ReservationNotFoundError(f"Резервирование с ID {reservation_id} не найдено")
        
        if not reservation.is_active:
            raise ValidationError("Резервирование неактивно")
        
        if reservation.expires_at and reservation.expires_at < datetime.now():
            raise ReservationExpiredError("Резервирование истекло")
        
        # Списываем товар
        product = self._product_repo.get_by_id(reservation.product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {reservation.product_id} не найден")
        
        product.quantity -= reservation.quantity
        self._product_repo.update(product)
        
        # Отменяем резерв
        self._reservation_repo.cancel(reservation_id)
        
        # Логируем списание
        operation = WarehouseOperation(
            product_id=reservation.product_id,
            operation_type=OperationType.SHIPMENT,
            quantity=reservation.quantity,
            comment=f"Списание по резерву {reservation_id} (заказ {reservation.order_id})"
        )
        self._operation_repo.create(operation)
        
        self._logger.info(f"Резервирование {reservation_id} подтверждено, товар списан")
        
        return {
            "product": product,
            "reservation": reservation,
            "operation": operation
        }
    
    def get_product_operations(self, product_id: int, 
                              operation_type: Optional[str] = None,
                              limit: int = 100) -> List[WarehouseOperation]:
        """Получить операции по товару"""
        product = self._product_repo.get_by_id(product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {product_id} не найден")
        
        op_type = None
        if operation_type:
            try:
                op_type = OperationType(operation_type)
            except ValueError:
                raise ValidationError(f"Некорректный тип операции: {operation_type}")
        
        return self._operation_repo.get_by_product(product_id, op_type, limit)
    
    def get_reserved_quantity(self, product_id: int) -> int:
        """Получить зарезервированное количество товара"""
        return self._get_reserved_quantity(product_id)
    
    def _get_reserved_quantity(self, product_id: int) -> int:
        """Внутренний метод для получения зарезервированного количества"""
        reservations = self._reservation_repo.get_by_product(product_id, active_only=True)
        # Очищаем истекшие резервы
        now = datetime.now()
        for res in reservations:
            if res.expires_at and res.expires_at < now:
                self._reservation_repo.cancel(res.id)
        # Пересчитываем после очистки
        reservations = self._reservation_repo.get_by_product(product_id, active_only=True)
        return sum(r.quantity for r in reservations)
    
    def get_inventory_value(self) -> float:
        """Получить общую стоимость товаров на складе"""
        products = self._product_repo.get_all()
        return sum(p.quantity * p.price for p in products)
    
    def perform_inventory(self, product_id: int, actual_quantity: int) -> Dict[str, Any]:
        """Проведение инвентаризации (пересчет)"""
        self._logger.info(f"Инвентаризация: product_id={product_id}, actual_quantity={actual_quantity}")
        
        product = self._product_repo.get_by_id(product_id)
        if not product:
            raise ProductNotFoundError(f"Товар с ID {product_id} не найден")
        
        if actual_quantity < 0:
            raise NegativeQuantityError("Количество не может быть отрицательным")
        
        old_quantity = product.quantity
        product.quantity = actual_quantity
        self._product_repo.update(product)
        
        operation = WarehouseOperation(
            product_id=product_id,
            operation_type=OperationType.RECEIPT if actual_quantity > old_quantity else OperationType.SHIPMENT,
            quantity=abs(actual_quantity - old_quantity),
            comment=f"Корректировка по инвентаризации: {old_quantity} -> {actual_quantity}"
        )
        self._operation_repo.create(operation)
        
        self._logger.info(f"Инвентаризация выполнена: {old_quantity} -> {actual_quantity}")
        
        return {
            "product": product,
            "old_quantity": old_quantity,
            "new_quantity": actual_quantity,
            "difference": actual_quantity - old_quantity
        }