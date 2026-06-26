import pytest
from sqlalchemy import inspect
from app.models import Product

class TestMigration:
    
    def test_column_exists(self, session):
        """Тест: колонка discount_percent существует"""
        inspector = inspect(session.get_bind())
        columns = [col["name"] for col in inspector.get_columns("products")]
        
        assert "discount_percent" in columns
        
        # Проверяем тип
        discount_col = next(col for col in inspector.get_columns("products") 
                           if col["name"] == "discount_percent")
        assert "FLOAT" in str(discount_col["type"]).upper()

    def test_default_value(self, session):
        """Тест: значение по умолчанию = 0.0"""
        product = Product(name="Test", price=100.0)
        session.add(product)
        session.commit()
        session.refresh(product)
        
        assert product.discount_percent == 0.0

    def test_can_update_value(self, session):
        """Тест: можно обновить значение"""
        product = Product(name="Test", price=100.0, discount_percent=15.0)
        session.add(product)
        session.commit()
        session.refresh(product)
        
        assert product.discount_percent == 15.0
        
        # Обновляем
        product.discount_percent = 30.0
        session.commit()
        session.refresh(product)
        assert product.discount_percent == 30.0

    def test_model_has_field(self):
        """Тест: модель имеет поле discount_percent"""
        assert hasattr(Product, "discount_percent")
        assert Product.discount_percent.default.arg == 0.0

    def test_multiple_products(self, session):
        """Тест: работает с несколькими продуктами"""
        products = [
            Product(name="Product 1", price=100.0, discount_percent=10.0),
            Product(name="Product 2", price=200.0, discount_percent=20.0),
            Product(name="Product 3", price=300.0, discount_percent=0.0),
        ]
        
        for p in products:
            session.add(p)
        session.commit()
        
        result = session.query(Product).all()
        assert len(result) == 3
        assert result[0].discount_percent == 10.0
        assert result[1].discount_percent == 20.0
        assert result[2].discount_percent == 0.0