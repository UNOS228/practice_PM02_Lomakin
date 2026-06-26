
import sys
import os

# Добавляем корневую папку в PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import Mock, patch
from datetime import datetime, timedelta
from typing import Optional

from app.services import WarehouseService
from app.repositories import (
    InMemoryProductRepository,
    InMemoryWarehouseOperationRepository,
    InMemoryReservationRepository
)
from app.exceptions import (
    ProductNotFoundError,
    InsufficientStockError,
    ReservationNotFoundError,
    ReservationExpiredError,
    ValidationError,
    NegativeQuantityError
)
from app.schemas import ProductCreate, ProductUpdate, WarehouseOperationCreate, ReservationCreate
from app.models import Product, OperationType, Reservation


class TestWarehouseService:
    """Тесты для WarehouseService"""
    
    @pytest.fixture
    def service(self):
        """Фикстура для создания сервиса с In-Memory репозиториями"""
        product_repo = InMemoryProductRepository()
        operation_repo = InMemoryWarehouseOperationRepository()
        reservation_repo = InMemoryReservationRepository()
        return WarehouseService(product_repo, operation_repo, reservation_repo)
    
    @pytest.fixture
    def sample_product(self, service):
        """Фикстура для создания тестового товара"""
        product_data = ProductCreate(
            name="Тестовый товар",
            sku="TEST-001",
            category="Тестовая категория",
            quantity=100,
            min_quantity=10,
            price=99.99
        )
        return service.add_product(product_data)
    
    # ===== Тесты для add_product =====
    
    def test_add_product_success(self, service):
        """Тест: успешное добавление товара"""
        product_data = ProductCreate(
            name="Новый товар",
            sku="NEW-001",
            category="Категория",
            quantity=50,
            min_quantity=5,
            price=100.0
        )
        
        product = service.add_product(product_data)
        
        assert product.id is not None
        assert product.name == "Новый товар"
        assert product.sku == "NEW-001"
        assert product.quantity == 50
    
    def test_add_product_duplicate_sku(self, service):
        """Тест: ошибка при добавлении товара с существующим SKU"""
        product_data = ProductCreate(
            name="Товар 1",
            sku="DUPLICATE",
            category="Категория",
            quantity=10,
            min_quantity=1,
            price=50.0
        )
        service.add_product(product_data)
        
        product_data.name = "Товар 2"
        with pytest.raises(ValidationError, match="Товар с SKU DUPLICATE уже существует"):
            service.add_product(product_data)
    
    # ===== Тесты для get_product =====
    
    def test_get_product_success(self, service, sample_product):
        """Тест: успешное получение товара по ID"""
        product = service.get_product(sample_product.id)
        
        assert product.id == sample_product.id
        assert product.name == sample_product.name
    
    def test_get_product_not_found(self, service):
        """Тест: ошибка при получении несуществующего товара"""
        with pytest.raises(ProductNotFoundError):
            service.get_product(999)
    
    def test_get_product_by_sku_success(self, service, sample_product):
        """Тест: успешное получение товара по SKU"""
        product = service.get_product_by_sku(sample_product.sku)
        
        assert product.id == sample_product.id
        assert product.sku == sample_product.sku
    
    def test_get_product_by_sku_not_found(self, service):
        """Тест: ошибка при получении товара по несуществующему SKU"""
        with pytest.raises(ProductNotFoundError):
            service.get_product_by_sku("NONEXISTENT")
    
    # ===== Тесты для search_products =====
    
    def test_search_products_success(self, service, sample_product):
        """Тест: успешный поиск товаров"""
        product_data = ProductCreate(
            name="Другой товар",
            sku="OTHER-001",
            category="Другая категория",
            quantity=20,
            min_quantity=5,
            price=50.0
        )
        service.add_product(product_data)
        
        results = service.search_products("Тестовый")
        assert len(results) == 1
        assert results[0].id == sample_product.id
    
    def test_search_products_by_category(self, service, sample_product):
        """Тест: поиск товаров по категории"""
        results = service.search_products("", "Тестовая категория")
        assert len(results) >= 1
        
        results = service.search_products("", "Несуществующая категория")
        assert len(results) == 0
    
    # ===== Тесты для receive_goods =====
    
    def test_receive_goods_success(self, service, sample_product):
        """Тест: успешная приемка товара"""
        old_quantity = sample_product.quantity
        
        operation_data = WarehouseOperationCreate(
            product_id=sample_product.id,
            operation_type=OperationType.RECEIPT,
            quantity=50,
            comment="Тестовая приемка"
        )
        
        result = service.receive_goods(operation_data)
        
        assert result["old_quantity"] == old_quantity
        assert result["new_quantity"] == old_quantity + 50
        assert result["product"].quantity == old_quantity + 50
    
    def test_receive_goods_product_not_found(self, service):
        """Тест: ошибка при приемке товара для несуществующего товара"""
        operation_data = WarehouseOperationCreate(
            product_id=999,
            operation_type=OperationType.RECEIPT,
            quantity=50,
            comment=""
        )
        
        with pytest.raises(ProductNotFoundError):
            service.receive_goods(operation_data)
    
    def test_receive_goods_negative_quantity(self, service, sample_product):
        """Тест: ошибка при приемке с отрицательным количеством"""
        # Pydantic выбрасывает ValidationError при создании объекта
        with pytest.raises(Exception) as exc_info:
            operation_data = WarehouseOperationCreate(
                product_id=sample_product.id,
                operation_type=OperationType.RECEIPT,
                quantity=-10,
                comment=""
            )
        # Проверяем, что это ошибка валидации Pydantic
        assert "greater than 0" in str(exc_info.value)
    
    # ===== Тесты для ship_goods =====
    
    def test_ship_goods_success(self, service, sample_product):
        """Тест: успешная отгрузка товара"""
        old_quantity = sample_product.quantity
        
        operation_data = WarehouseOperationCreate(
            product_id=sample_product.id,
            operation_type=OperationType.SHIPMENT,
            quantity=30,
            comment="Тестовая отгрузка"
        )
        
        result = service.ship_goods(operation_data)
        
        assert result["old_quantity"] == old_quantity
        assert result["new_quantity"] == old_quantity - 30
    
    def test_ship_goods_insufficient_stock(self, service, sample_product):
        """Тест: ошибка при отгрузке при недостаточном количестве"""
        operation_data = WarehouseOperationCreate(
            product_id=sample_product.id,
            operation_type=OperationType.SHIPMENT,
            quantity=200,
            comment=""
        )
        
        with pytest.raises(InsufficientStockError):
            service.ship_goods(operation_data)
    
    def test_ship_goods_product_not_found(self, service):
        """Тест: ошибка при отгрузке для несуществующего товара"""
        operation_data = WarehouseOperationCreate(
            product_id=999,
            operation_type=OperationType.SHIPMENT,
            quantity=10,
            comment=""
        )
        
        with pytest.raises(ProductNotFoundError):
            service.ship_goods(operation_data)
    
    def test_ship_goods_negative_quantity(self, service, sample_product):
        """Тест: ошибка при отгрузке с отрицательным количеством"""
        # Pydantic выбрасывает ValidationError при создании объекта
        with pytest.raises(Exception) as exc_info:
            operation_data = WarehouseOperationCreate(
                product_id=sample_product.id,
                operation_type=OperationType.SHIPMENT,
                quantity=-5,
                comment=""
            )
        assert "greater than 0" in str(exc_info.value)
    
    # ===== Тесты для reserve_goods =====
    
    def test_reserve_goods_success(self, service, sample_product):
        """Тест: успешное резервирование товара"""
        reservation_data = ReservationCreate(
            product_id=sample_product.id,
            order_id=1,
            quantity=10,
            expires_in_hours=24
        )
        
        reservation = service.reserve_goods(reservation_data)
        
        assert reservation.id is not None
        assert reservation.product_id == sample_product.id
        assert reservation.quantity == 10
        assert reservation.is_active == True
        assert reservation.expires_at is not None
    
    def test_reserve_goods_insufficient_stock(self, service, sample_product):
        """Тест: ошибка при резервировании больше чем доступно"""
        reservation_data = ReservationCreate(
            product_id=sample_product.id,
            order_id=1,
            quantity=150,
            expires_in_hours=24
        )
        
        with pytest.raises(InsufficientStockError):
            service.reserve_goods(reservation_data)
    
    def test_reserve_goods_product_not_found(self, service):
        """Тест: ошибка при резервировании для несуществующего товара"""
        reservation_data = ReservationCreate(
            product_id=999,
            order_id=1,
            quantity=10,
            expires_in_hours=24
        )
        
        with pytest.raises(ProductNotFoundError):
            service.reserve_goods(reservation_data)
    
    # ===== Тесты для cancel_reservation =====
    
    def test_cancel_reservation_success(self, service, sample_product):
        """Тест: успешная отмена резервирования"""
        reservation_data = ReservationCreate(
            product_id=sample_product.id,
            order_id=1,
            quantity=10,
            expires_in_hours=24
        )
        reservation = service.reserve_goods(reservation_data)
        
        result = service.cancel_reservation(reservation.id)
        
        assert result == True
        
        canceled = service._reservation_repo.get_by_id(reservation.id)
        assert canceled.is_active == False
    
    def test_cancel_reservation_not_found(self, service):
        """Тест: ошибка при отмене несуществующего резерва"""
        with pytest.raises(ReservationNotFoundError):
            service.cancel_reservation(999)
    
    # ===== Тесты для confirm_reservation =====
    
    def test_confirm_reservation_success(self, service, sample_product):
        """Тест: успешное подтверждение резерва"""
        old_quantity = sample_product.quantity
        
        reservation_data = ReservationCreate(
            product_id=sample_product.id,
            order_id=1,
            quantity=10,
            expires_in_hours=24
        )
        reservation = service.reserve_goods(reservation_data)
        
        result = service.confirm_reservation(reservation.id)
        
        assert result["product"].quantity == old_quantity - 10
        assert result["reservation"].id == reservation.id
        
        canceled = service._reservation_repo.get_by_id(reservation.id)
        assert canceled.is_active == False
    
    def test_confirm_reservation_expired(self, service, sample_product):
        """Тест: ошибка при подтверждении истекшего резерва"""
        reservation_data = ReservationCreate(
            product_id=sample_product.id,
            order_id=1,
            quantity=10,
            expires_in_hours=1
        )
        reservation = service.reserve_goods(reservation_data)
        
        # Делаем резерв просроченным вручную
        reservation.expires_at = datetime.now() - timedelta(hours=2)
        service._reservation_repo.update(reservation)
        
        with pytest.raises(ReservationExpiredError):
            service.confirm_reservation(reservation.id)
    
    # ===== Тесты для get_low_stock_products =====
    
    def test_get_low_stock_products(self, service, sample_product):
        """Тест: получение товаров с низким остатком"""
        low_stock_data = ProductCreate(
            name="Товар с низким остатком",
            sku="LOW-001",
            category="Тестовая категория",
            quantity=3,
            min_quantity=10,
            price=10.0
        )
        low_stock = service.add_product(low_stock_data)
        
        low_stock_products = service.get_low_stock_products(threshold=5)
        
        assert len(low_stock_products) >= 1
        assert any(p.id == low_stock.id for p in low_stock_products)
    
    # ===== Тесты для get_product_operations =====
    
    def test_get_product_operations(self, service, sample_product):
        """Тест: получение операций по товару"""
        receive_data = WarehouseOperationCreate(
            product_id=sample_product.id,
            operation_type=OperationType.RECEIPT,
            quantity=50,
            comment="Приемка"
        )
        service.receive_goods(receive_data)
        
        ship_data = WarehouseOperationCreate(
            product_id=sample_product.id,
            operation_type=OperationType.SHIPMENT,
            quantity=20,
            comment="Отгрузка"
        )
        service.ship_goods(ship_data)
        
        operations = service.get_product_operations(sample_product.id)
        
        assert len(operations) >= 2
        
        receipts = service.get_product_operations(
            sample_product.id, 
            operation_type="receipt"
        )
        assert len(receipts) >= 1
        assert all(op.operation_type == OperationType.RECEIPT for op in receipts)
    
    # ===== Тесты для get_inventory_value =====
    
    def test_get_inventory_value(self, service, sample_product):
        """Тест: получение общей стоимости товаров"""
        value = service.get_inventory_value()
        
        expected = sample_product.quantity * sample_product.price
        assert value == expected
        
        product_data = ProductCreate(
            name="Еще товар",
            sku="MORE-001",
            category="Категория",
            quantity=10,
            min_quantity=2,
            price=50.0
        )
        another = service.add_product(product_data)
        
        new_value = service.get_inventory_value()
        assert new_value == expected + (another.quantity * another.price)
    
    # ===== Тесты для perform_inventory =====
    
    def test_perform_inventory_success(self, service, sample_product):
        """Тест: успешное проведение инвентаризации"""
        old_quantity = sample_product.quantity
        new_quantity = old_quantity + 20
        
        result = service.perform_inventory(sample_product.id, new_quantity)
        
        assert result["old_quantity"] == old_quantity
        assert result["new_quantity"] == new_quantity
        assert result["difference"] == 20
        
        updated = service.get_product(sample_product.id)
        assert updated.quantity == new_quantity
    
    def test_perform_inventory_negative_quantity(self, service, sample_product):
        """Тест: ошибка при инвентаризации с отрицательным количеством"""
        with pytest.raises(NegativeQuantityError):
            service.perform_inventory(sample_product.id, -10)
    
    def test_perform_inventory_product_not_found(self, service):
        """Тест: ошибка при инвентаризации несуществующего товара"""
        with pytest.raises(ProductNotFoundError):
            service.perform_inventory(999, 100)
    
    # ===== Тесты для get_reserved_quantity =====
    
    def test_get_reserved_quantity(self, service, sample_product):
        """Тест: получение зарезервированного количества"""
        reservation_data = ReservationCreate(
            product_id=sample_product.id,
            order_id=1,
            quantity=10,
            expires_in_hours=24
        )
        service.reserve_goods(reservation_data)
        
        reservation_data2 = ReservationCreate(
            product_id=sample_product.id,
            order_id=2,
            quantity=15,
            expires_in_hours=24
        )
        service.reserve_goods(reservation_data2)
        
        reserved = service.get_reserved_quantity(sample_product.id)
        assert reserved == 25