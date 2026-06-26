from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Product

def main():
    print("🚀 Проверка Варианта 9")
    print("=" * 50)
    
    # Создаем БД
    engine = create_engine("sqlite:///test.db")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Добавляем данные
    products = [
        Product(name="Ноутбук", price=50000, discount_percent=10),
        Product(name="Телефон", price=30000, discount_percent=5),
        Product(name="Наушники", price=3000, discount_per
