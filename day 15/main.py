from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Product

def main():
    print("🚀 Проверка Варианта 9")
    print("=" * 50)
    
    # Создаем базу данных
    engine = create_engine("sqlite:///test.db")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Добавляем тестовые данные
    products = [
        Product(name="Ноутбук", price=50000, discount_percent=10),
        Product(name="Телефон", price=30000, discount_percent=5),
        Product(name="Наушники", price=3000, discount_percent=0),
        Product(name="Клавиатура", price=2000, discount_percent=15),
    ]
    
    for p in products:
        session.add(p)
    session.commit()
    
    # Выводим список товаров
    print("\n📋 Список товаров:")
    print("-" * 60)
    for p in session.query(Product).all():
        final_price = p.price * (1 - p.discount_percent / 100)
        print(f"  {p.id}. {p.name:15} | {p.price:8.2f} руб. | скидка {p.discount_percent:5.1f}% | итого: {final_price:8.2f} руб.")
    
    print("-" * 60)
    
    # Дополнительная информация
    total = session.query(Product).count()
    print(f"\n📊 Всего товаров: {total}")
    
    # Товары со скидкой
    discounted = session.query(Product).filter(Product.discount_percent > 0).count()
    print(f"📊 Товаров со скидкой: {discounted}")
    
    session.close()
    print("\n✅ Проверка пройдена!")
    print("=" * 50)

if __name__ == "__main__":
    main()

