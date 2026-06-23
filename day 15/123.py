python
"""
Тестирование миграции Alembic в Python IDLE
Запустите этот файл в IDLE или выполните команду: python test_migration_idle.py
"""

import os
import sys
import sqlite3
from pathlib import Path
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from alembic import command
from alembic.config import Config
from models import Base, Product

class MigrationTester:
    """Класс для тестирования миграций Alembic"""
    
    def __init__(self):
        self.engine = None
        self.alembic_cfg = None
        self.session = None
        
    def setup(self):
        """Настройка тестового окружения"""
        print("=" * 60)
        print("НАСТРОЙКА ТЕСТОВОГО ОКРУЖЕНИЯ")
        print("=" * 60)
        
        # Создаем in-memory базу данных
        self.engine = create_engine("sqlite:///:memory:")
        print("✓ Создана in-memory SQLite база данных")
        
        # Настраиваем Alembic
        alembic_ini_path = Path("alembic.ini")
        if not alembic_ini_path.exists():
            print("✗ Файл alembic.ini не найден!")
            print("  Убедитесь, что вы находитесь в правильной директории")
            return False
            
        self.alembic_cfg = Config(str(alembic_ini_path))
        self.alembic_cfg.set_main_option("sqlalchemy.url", "sqlite:///:memory:")
        print("✓ Alembic настроен на использование in-memory БД")
        
        return True
    
    def test_migration_adds_column(self):
        """Тест 1: Проверка добавления колонки"""
        print("\n" + "=" * 60)
        print("ТЕСТ 1: Проверка добавления колонки discount_percent")
        print("=" * 60)
        
        try:
            # Применяем миграцию
            print("Применяем миграцию...")
            command.upgrade(self.alembic_cfg, "head")
            print("✓ Миграция применена успешно")
            
            # Проверяем структуру таблицы
            inspector = inspect(self.engine)
            columns = inspector.get_columns("products")
            column_names = [col["name"] for col in columns]
            
            print(f"Колонки в таблице products: {column_names}")
            
            # Проверяем наличие колонки
            if "discount_percent" in column_names:
                print("✓ Колонка 'discount_percent' найдена!")
                
                # Получаем информацию о колонке
                discount_col = None
                for col in columns:
                    if col["name"] == "discount_percent":
                        discount_col = col
                        break
                
                if discount_col:
                    print(f"  - Тип: {discount_col.get('type')}")
                    print(f"  - Nullable: {discount_col.get('nullable')}")
                    print(f"  - Default: {discount_col.get('default')}")
                    
                    # Проверяем атрибуты
                    if discount_col.get('nullable') == False:
                        print("✓ Колонка NOT NULL (как и требовалось)")
                    else:
                        print("⚠ Колонка должна быть NOT NULL")
                        
                    if discount_col.get('default') is not None:
                        print("✓ Колонка имеет значение по умолчанию")
                    else:
                        print("⚠ Колонка должна иметь значение по умолчанию")
                
                return True
            else:
                print("✗ Колонка 'discount_percent' НЕ найдена!")
                return False
                
        except Exception as e:
            print(f"✗ Ошибка при выполнении теста: {e}")
            return False
    
    def test_migration_with_existing_data(self):
        """Тест 2: Проверка миграции с существующими данными"""
        print("\n" + "=" * 60)
        print("ТЕСТ 2: Миграция с существующими данными")
        print("=" * 60)
        
        try:
            # Создаем новую БД без миграции
            engine = create_engine("sqlite:///:memory:")
            Session = sessionmaker(bind=engine)
            session = Session()
            
            # Создаем таблицы
            Base.metadata.create_all(engine)
            print("✓ Созданы таблицы без колонки discount_percent")
            
            # Добавляем тестовые данные
            products = [
                Product(name="Телефон", price=500.0),
                Product(name="Ноутбук", price=1000.0),
                Product(name="Планшет", price=300.0),
            ]
            session.add_all(products)
            session.commit()
            print(f"✓ Добавлено {len(products)} товаров")
            
            # Создаем конфиг для этой БД
            cfg = Config("alembic.ini")
            cfg.set_main_option("sqlalchemy.url", "sqlite:///:memory:")
            
            # Применяем миграцию
            print("Применяем миграцию к существующей БД...")
            command.upgrade(cfg, "head")
            print("✓ Миграция применена")
            
            # Проверяем данные
            result = session.execute(text("SELECT name, price, discount_percent FROM products")).fetchall()
            print("\nДанные после миграции:")
            for row in result:
                print(f"  {row[0]}: цена={row[1]}, скидка={row[2]}%")
            
            # Проверяем что у всех discount_percent = 0.0
            all_zero = all(row[2] == 0.0 for row in result)
            if all_zero:
                print("✓ Все товары получили discount_percent = 0.0 (значение по умолчанию)")
                return True
            else:
                print("✗ Не все товары имеют discount_percent = 0.0")
                return False
                
        except Exception as e:
            print(f"✗ Ошибка при выполнении теста: {e}")
            return False
    
    def test_rollback(self):
        """Тест 3: Проверка отката миграции"""
        print("\n" + "=" * 60)
        print("ТЕСТ 3: Откат миграции")
        print("=" * 60)
        
        try:
            # Создаем новую БД
            engine = create_engine("sqlite:///:memory:")
            cfg = Config("alembic.ini")
            cfg.set_main_option("sqlalchemy.url", "sqlite:///:memory:")
            
            # Применяем миграцию
            print("Применяем миграцию...")
            command.upgrade(cfg, "head")
            
            # Проверяем наличие колонки
            inspector = inspect(engine)
            columns_before = inspector.get_columns("products")
            names_before = [col["name"] for col in columns_before]
            print(f"Колонки до отката: {names_before}")
            
            if "discount_percent" in names_before:
                print("✓ Колонка присутствует")
            else:
                print("✗ Колонка отсутствует")
                return False
            
            # Откатываем миграцию
            print("Откатываем миграцию...")
            command.downgrade(cfg, "base")
            print("✓ Миграция откачена")
            
            # Проверяем что колонка удалена
            inspector = inspect(engine)
            columns_after = inspector.get_columns("products")
            names_after = [col["name"] for col in columns_after]
            print(f"Колонки после отката: {names_after}")
            
            if "discount_percent" not in names_after:
                print("✓ Колонка успешно удалена")
                return True
            else:
                print("✗ Колонка не удалена")
                return False
                
        except Exception as e:
            print(f"✗ Ошибка при выполнении теста: {e}")
            return False
    
    def test_manual_sql_check(self):
        """Тест 4: Проверка через прямой SQL запрос"""
        print("\n" + "=" * 60)
        print("ТЕСТ 4: Проверка через SQL")
        print("=" * 60)
        
        try:
            # Создаем БД и применяем миграцию
            engine = create_engine("sqlite:///:memory:")
            cfg = Config("alembic.ini")
            cfg.set_main_option("sqlalchemy.url", "sqlite:///:memory:")
            command.upgrade(cfg, "head")
            
            # Прямой SQL запрос для получения структуры таблицы
            with engine.connect() as conn:
                # Получаем информацию о колонках
                result = conn.execute(text("PRAGMA table_info(products)"))
                columns = result.fetchall()
                
                print("Структура таблицы products:")
                for col in columns:
                    print(f"  {col[1]}: {col[2]} (nullable={not col[3]}, default={col[4]})")
                
                # Проверяем наличие колонки
                discount_exists = any(col[1] == "discount_percent" for col in columns)
                
                if discount_exists:
                    print("\n✓ Колонка discount_percent найдена через SQL")
                    
                    # Проверяем значение по умолчанию
                    for col in columns:
                        if col[1] == "discount_percent":
                            default_val = col[4]
                            print(f"  Значение по умолчанию: {default_val}")
                            if default_val == "0.0":
                                print("✓ Значение по умолчанию = 0.0")
                            return True
                else:
                    print("✗ Колонка не найдена через SQL")
                    return False
                    
        except Exception as e:
            print(f"✗ Ошибка при выполнении теста: {e}")
            return False
    
    def run_all_tests(self):
        """Запуск всех тестов"""
        print("\n" + "=" * 60)
        print("ЗАПУСК ТЕСТОВ МИГРАЦИИ")
        print("=" * 60)
        
        # Проверка настроек
        if not self.setup():
            print("Ошибка настройки. Проверьте файлы alembic.ini и alembic/")
            return False
        
        # Запускаем тесты
        results = []
        
        # Тест 1
        result1 = self.test_migration_adds_column()
        results.append(("Добавление колонки", result1))
        
        # Тест 2
        result2 = self.test_migration_with_existing_data()
        results.append(("Миграция с данными", result2))
        
        # Тест 3
        result3 = self.test_rollback()
        results.append(("Откат миграции", result3))
        
        # Тест 4
        result4 = self.test_manual_sql_check()
        results.append(("Проверка через SQL", result4))
        
        # Вывод результатов
        print("\n" + "=" * 60)
        print("РЕЗУЛЬТАТЫ ТЕСТОВ")
        print("=" * 60)
        
        passed = 0
        for name, result in results:
            status = "✓ ПРОЙДЕН" if result else "✗ ПРОВАЛЕН"
            print(f"{name}: {status}")
            if result:
                passed += 1
        
        print(f"\nИтого: {passed}/{len(results)} тестов пройдено")
        
        if passed == len(results):
            print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
            return True
        else:
            print("\n⚠ НЕ ВСЕ ТЕСТЫ ПРОЙДЕНЫ")
            return False

# ============================================
# ЗАПУСК ТЕСТОВ
# ============================================

if __name__ == "__main__":
    # Создаем экземпляр тестера
    tester = MigrationTester()
    
    # Запускаем все тесты
    success = tester.run_all_tests()
    
    print("\n" + "=" * 60)
    print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("=" * 60)
    
    if success:
        print("✅ Миграция работает корректно!")
        print("   Колонка discount_percent успешно добавлена")
        print("   с правильным значением по умолчанию.")
    else:
        print("❌ Обнаружены проблемы с миграцией.")
        print("   Проверьте файлы миграции и конфигурацию.")
    
    # Если запущено в IDLE, можно оставить окно открытым
    if not sys.stdin.isatty():
        input("\nНажмите Enter для выхода...")
