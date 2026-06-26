import sys
import os

# Добавляем текущую папку в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services import WarehouseService
from app.repositories import (
    InMemoryProductRepository,
    InMemoryWarehouseOperationRepository,
    InMemoryReservationRepository
)
from app.schemas import ProductCreate, WarehouseOperationCreate, ReservationCreate
from app.models import OperationType


def main():
    """Демонстрация работы складской системы"""
    
    print("=" * 70)
    print("СИСТЕМА УПРАВЛЕНИЯ СКЛАДОМ".center(70))
    print("=" * 70)
    
    # Создаем репозитории
    product_repo = InMemoryProductRepository()
    operation_repo = InMemoryWarehouseOperationRepository()
    reservation_repo = InMemoryReservationRepository()
    
    # Создаем сервис
    service = WarehouseService(product_repo, operation_repo, reservation_repo)
    
    # 1. ДОБАВЛЕНИЕ ТОВАРОВ
    print("\n1. ДОБАВЛЕНИЕ ТОВАРОВ")
    print("-" * 50)
    
    product1 = service.add_product(ProductCreate(
        name="Ноутбук Lenovo IdeaPad",
        sku="NB-001",
        category="Электроника",
        quantity=10,
        min_quantity=3,
        price=45000.0
    ))
    print(f"✅ Добавлен: {product1.name} (SKU: {product1.sku}, кол-во: {product1.quantity} шт.)")
    
    product2 = service.add_product(ProductCreate(
        name="Мышь беспроводная Logitech",
        sku="MS-001",
        category="Аксессуары",
        quantity=50,
        min_quantity=10,
        price=1500.0
    ))
    print(f"✅ Добавлен: {product2.name} (SKU: {product2.sku}, кол-во: {product2.quantity} шт.)")
    
    product3 = service.add_product(ProductCreate(
        name="Клавиатура механическая",
        sku="KB-001",
        category="Аксессуары",
        quantity=20,
        min_quantity=5,
        price=5000.0
    ))
    print(f"✅ Добавлен: {product3.name} (SKU: {product3.sku}, кол-во: {product3.quantity} шт.)")
    
    # 2. ПОИСК ТОВАРОВ
    print("\n2. ПОИСК ТОВАРОВ")
    print("-" * 50)
    
    results = service.search_products("Ноут")
    print(f"🔍 По запросу 'Ноут' найдено: {len(results)} товаров")
    for p in results:
        print(f"   - {p.name} (SKU: {p.sku})")
    
    results = service.search_products("Мышь")
    print(f"🔍 По запросу 'Мышь' найдено: {len(results)} товаров")
    for p in results:
        print(f"   - {p.name} (SKU: {p.sku})")
    
    # 3. ПРИЕМКА ТОВАРА
    print("\n3. ПРИЕМКА ТОВАРА")
    print("-" * 50)
    
    old_qty = product1.quantity
    result = service.receive_goods(WarehouseOperationCreate(
        product_id=product1.id,
        operation_type=OperationType.RECEIPT,
        quantity=5,
        comment="Поступление от поставщика"
    ))
    print(f"✅ Принято {result['operation'].quantity} шт. товара '{product1.name}'")
    print(f"   Было: {old_qty} шт., Стало: {result['product'].quantity} шт.")
    
    # 4. РЕЗЕРВИРОВАНИЕ ТОВАРА
    print("\n4. РЕЗЕРВИРОВАНИЕ ТОВАРА")
    print("-" * 50)
    
    reservation = service.reserve_goods(ReservationCreate(
        product_id=product1.id,
        order_id=1001,
        quantity=2,
        expires_in_hours=48
    ))
    print(f"✅ Зарезервировано {reservation.quantity} шт. товара '{product1.name}'")
    print(f"   Заказ №{reservation.order_id}, истекает: {reservation.expires_at}")
    
    # 5. ОТГРУЗКА ТОВАРА
    print("\n5. ОТГРУЗКА ТОВАРА")
    print("-" * 50)
    
    old_qty = product2.quantity
    result = service.ship_goods(WarehouseOperationCreate(
        product_id=product2.id,
        operation_type=OperationType.SHIPMENT,
        quantity=10,
        comment="Отгрузка клиенту"
    ))
    print(f"✅ Отгружено {result['operation'].quantity} шт. товара '{product2.name}'")
    print(f"   Было: {old_qty} шт., Стало: {result['product'].quantity} шт.")
    
    # 6. ПРОВЕРКА НИЗКИХ ОСТАТКОВ
    print("\n6. ТОВАРЫ С НИЗКИМ ОСТАТКОМ")
    print("-" * 50)
    
    low_stock = service.get_low_stock_products(threshold=10)
    if low_stock:
        print("⚠️ Товары с остатком менее 10 шт.:")
        for p in low_stock:
            print(f"   - {p.name}: {p.quantity} шт. (мин. {p.min_quantity} шт.)")
    else:
        print("✅ Все товары в достаточном количестве")
    
    # 7. ИНВЕНТАРИЗАЦИЯ
    print("\n7. ИНВЕНТАРИЗАЦИЯ")
    print("-" * 50)
    
    current_qty = product3.quantity
    actual_qty = current_qty + 3
    result = service.perform_inventory(product3.id, actual_qty)
    print(f"✅ Инвентаризация для товара '{product3.name}'")
    print(f"   Было: {current_qty} шт., Стало: {actual_qty} шт.")
    print(f"   Разница: +{result['difference']} шт.")
    
    # 8. ОБЩАЯ СТОИМОСТЬ
    print("\n8. ОБЩАЯ СТОИМОСТЬ ТОВАРОВ")
    print("-" * 50)
    
    total_value = service.get_inventory_value()
    print(f"💰 Общая стоимость: {total_value:,.2f} руб.")
    
    # 9. ИСТОРИЯ ОПЕРАЦИЙ
    print("\n9. ИСТОРИЯ ОПЕРАЦИЙ")
    print("-" * 50)
    
    operations = service.get_product_operations(product1.id, limit=5)
    print(f"📋 Последние операции для товара '{product1.name}':")
    for op in operations:
        emoji = "📥" if op.operation_type.value == "receipt" else "📤"
        print(f"   {emoji} {op.operation_type.value}: {op.quantity} шт. ({op.created_at.strftime('%H:%M')})")
        if op.comment:
            print(f"      {op.comment}")
    
    # 10. ВСЕ ТОВАРЫ
    print("\n10. ВСЕ ТОВАРЫ НА СКЛАДЕ")
    print("-" * 50)
    
    all_products = service.get_all_products()
    print(f"📦 Всего товаров: {len(all_products)}")
    print()
    print(f"{'ID':<4} {'Название':<30} {'SKU':<10} {'Кол-во':<8} {'Цена':>10}")
    print("-" * 65)
    for p in all_products:
        print(f"{p.id:<4} {p.name[:29]:<30} {p.sku:<10} {p.quantity:<8} {p.price:>10,.2f}")
    
    print("\n" + "=" * 70)
    print("✅ ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА".center(70))
    print("=" * 70)


if __name__ == "__main__":
    main() 
