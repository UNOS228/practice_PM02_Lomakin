import pymysql
import bcrypt

# Настройки подключения к MySQL
config = {
    'host': 'localhost',
    'user': 'root',
    'password': '8v75z5',  
    'database': 'RONALDO',
    'cursorclass': pymysql.cursors.DictCursor
}

def init_database():
    try:
        # Подключаемся к MySQL
        print("Подключение к MySQL...")
        connection = pymysql.connect(
            host=config['host'],
            user=config['user'],
            password=config['password'],
            cursorclass=pymysql.cursors.DictCursor
        )
        
        cursor = connection.cursor()
        
        # Создаём базу данных
        cursor.execute("CREATE DATABASE IF NOT EXISTS RONALDO")
        print("✅ База данных 'RONALDO' создана")
        
        # Выбираем базу данных
        cursor.execute("USE RONALDO")
        
        # Создаём таблицу Users
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Users (
                user_id INT PRIMARY KEY AUTO_INCREMENT,
                login VARCHAR(50) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                role ENUM('admin', 'worker') NOT NULL DEFAULT 'worker',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("✅ Таблица 'Users' создана")
        
        # Проверяем есть ли пользователи
        cursor.execute("SELECT COUNT(*) as count FROM Users")
        result = cursor.fetchone()
        
        if result['count'] == 0:
            # Создаём тестовых пользователей
            admin_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
            worker_hash = bcrypt.hashpw('worker123'.encode('utf-8'), bcrypt.gensalt())
            
            cursor.execute("""
                INSERT INTO Users (login, password_hash, role) 
                VALUES (%s, %s, %s)
            """, ('admin', admin_hash.decode('utf-8'), 'admin'))
            
            cursor.execute("""
                INSERT INTO Users (login, password_hash, role) 
                VALUES (%s, %s, %s)
            """, ('worker', worker_hash.decode('utf-8'), 'worker'))
            
            connection.commit()
            print("\n✅ Тестовые пользователи созданы:")
            print("   Логин: admin, Пароль: admin123 (администратор)")
            print("   Логин: worker, Пароль: worker123 (работник)")
        else:
            print("✅ Пользователи уже существуют")
        
        cursor.close()
        connection.close()
        print("\n✅ База данных успешно инициализирована!")
        
    except pymysql.Error as e:
        print(f"❌ Ошибка: {e}")
        print("\nПроверьте:")
        print("1. Запущен ли MySQL сервер")
        print("2. Правильный ли пароль в config")

if __name__ == '__main__':
    init_database()