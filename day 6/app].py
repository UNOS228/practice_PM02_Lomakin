import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error

# ==================================================
# Функция подключения к вашей БД
# ==================================================
def connect_db():
    """Подключение к базе данных MySQL"""
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="8v75z5",          # ⚠️ ВВЕДИТЕ ВАШ ПАРОЛЬ
            database="ronaldo"
        )
        return connection
    except Error as e:
        messagebox.showerror("Ошибка БД", f"Не удалось подключиться: {e}")
        return None

# ==================================================
# Класс приложения для работы с любой таблицей
# ==================================================
class DatabaseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Библиотека - Управление данными")
        self.root.geometry("1000x600")
        
        # Список доступных таблиц
        self.tables = {
            "books": "КНИГИ",
            "readers": "ЧИТАТЕЛИ",
            "loans": "ВЫДАЧИ",
            "authors": "АВТОРЫ",
            "fines": "ШТРАФЫ"
        }
        
        # Конфигурации для каждой таблицы (поля, типы, ключи)
        self.table_configs = {
            "books": {
                "columns": [
                    {"name": "id_книги", "label": "ID", "pk": True, "auto_increment": True, "required": False},
                    {"name": "название", "label": "Название", "required": True},
                    {"name": "автор", "label": "Автор", "required": True},
                    {"name": "год", "label": "Год", "required": False},
                    {"name": "isbn", "label": "ISBN", "required": False},
                    {"name": "количество_экземпляров", "label": "Кол-во", "required": False},
                    {"name": "pages", "label": "Страниц", "required": False}
                ]
            },
            "readers": {
                "columns": [
                    {"name": "id_читателя", "label": "ID", "pk": True, "auto_increment": True, "required": False},
                    {"name": "ФИО", "label": "ФИО", "required": True},
                    {"name": "Дата_рождения", "label": "Дата рождения", "required": False},
                    {"name": "телефон", "label": "Телефон", "required": False},
                    {"name": "адрес", "label": "Адрес", "required": False},
                    {"name": "Дата_регистрации", "label": "Дата регистрации", "required": False}
                ]
            },
            "loans": {
                "columns": [
                    {"name": "id_выдачи", "label": "ID", "pk": True, "auto_increment": True, "required": False},
                    {"name": "id_читателя", "label": "ID читателя", "required": True},
                    {"name": "id_книги", "label": "ID книги", "required": True},
                    {"name": "дата_выдачи", "label": "Дата выдачи", "required": True},
                    {"name": "дата_возврата_план", "label": "План возврата", "required": True},
                    {"name": "дата_возврата_факт", "label": "Факт возврата", "required": False},
                    {"name": "статус", "label": "Статус", "required": False}
                ]
            },
            "authors": {
                "columns": [
                    {"name": "id_автора", "label": "ID", "pk": True, "auto_increment": True, "required": False},
                    {"name": "ФИО", "label": "ФИО автора", "required": True}
                ]
            },
            "fines": {
                "columns": [
                    {"name": "id_штрафа", "label": "ID", "pk": True, "auto_increment": True, "required": False},
                    {"name": "id_читателя", "label": "ID читателя", "required": True},
                    {"name": "сумма", "label": "Сумма", "required": True},
                    {"name": "причина", "label": "Причина", "required": False},
                    {"name": "статус", "label": "Статус (0-неопл,1-опл)", "required": False}
                ]
            }
        }
        
        # Текущая таблица
        self.current_table = "books"
        self.columns = []
        self.entries = {}
        self.tree = None
        
        # Создаём интерфейс выбора таблицы
        self.create_table_selector()
        
        # Загружаем конфигурацию текущей таблицы
        self.load_table_config()
        
        # Создаём интерфейс для данных
        self.create_data_widgets()
        
        # Загружаем данные
        self.refresh_table()
    
    def create_table_selector(self):
        """Создание панели выбора таблицы"""
        selector_frame = tk.Frame(self.root, bg="#f0f0f0", relief=tk.RAISED, bd=2)
        selector_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(selector_frame, text="Выберите таблицу:", font=("Arial", 12, "bold"), 
                 bg="#f0f0f0").pack(side=tk.LEFT, padx=10, pady=5)
        
        self.table_var = tk.StringVar(value="books")
        self.table_combo = ttk.Combobox(selector_frame, textvariable=self.table_var, 
                                         values=list(self.tables.keys()), 
                                         state="readonly", width=20, font=("Arial", 11))
        self.table_combo.pack(side=tk.LEFT, padx=10, pady=5)
        self.table_combo.bind("<<ComboboxSelected>>", self.on_table_change)
        
        # Отображаем русское название текущей таблицы
        self.table_label = tk.Label(selector_frame, text="→ КНИГИ", font=("Arial", 12, "bold"), 
                                     fg="blue", bg="#f0f0f0")
        self.table_label.pack(side=tk.LEFT, padx=20, pady=5)
    
    def on_table_change(self, event):
        """Обработка смены таблицы"""
        self.current_table = self.table_var.get()
        # Обновляем отображение
        self.table_label.config(text=f"→ {self.tables[self.current_table]}")
        # Перезагружаем конфигурацию
        self.load_table_config()
        # Перестраиваем интерфейс
        self.rebuild_interface()
    
    def load_table_config(self):
        """Загрузка конфигурации для текущей таблицы"""
        self.columns = self.table_configs[self.current_table]["columns"].copy()
    
    def rebuild_interface(self):
        """Перестроение интерфейса при смене таблицы"""
        # Удаляем старые виджеты (кроме селектора)
        for widget in self.root.winfo_children():
            if widget != self.root.winfo_children()[0]:  # сохраняем селектор
                widget.destroy()
        
        # Создаём новые виджеты
        self.create_data_widgets()
        self.refresh_table()
    
    def create_data_widgets(self):
        """Создание всех элементов интерфейса для работы с данными"""
        
        # === Рамка для полей ввода ===
        input_frame = tk.Frame(self.root)
        input_frame.pack(pady=10)
        
        self.entries = {}
        
        # Создаём поля для каждого столбца (кроме PK с AUTO_INCREMENT)
        col_index = 0
        for col in self.columns:
            # Пропускаем PK с AUTO_INCREMENT
            if col.get('pk') and col.get('auto_increment'):
                continue
            
            # Метка
            label = tk.Label(input_frame, text=f"{col['label']}:", font=("Arial", 10, "bold"))
            label.grid(row=0, column=col_index*2, padx=5, pady=5, sticky="e")
            
            # Поле ввода
            entry = tk.Entry(input_frame, width=25, font=("Arial", 10))
            entry.grid(row=0, column=col_index*2+1, padx=5, pady=5)
            self.entries[col['name']] = entry
            col_index += 1
        
        # === Кнопки ===
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)
        
        tk.Button(button_frame, text="➕ Добавить", command=self.add_record, 
                  bg="#90EE90", width=12, font=("Arial", 10)).grid(row=0, column=0, padx=5)
        tk.Button(button_frame, text="✏️ Обновить", command=self.update_record, 
                  bg="#FFD700", width=12, font=("Arial", 10)).grid(row=0, column=1, padx=5)
        tk.Button(button_frame, text="🗑️ Удалить", command=self.delete_record, 
                  bg="#FF6347", width=12, font=("Arial", 10)).grid(row=0, column=2, padx=5)
        tk.Button(button_frame, text="🧹 Очистить", command=self.clear_entries, 
                  width=12, font=("Arial", 10)).grid(row=0, column=3, padx=5)
        tk.Button(button_frame, text="🔄 Показать всех", command=self.refresh_table, 
                  width=15, font=("Arial", 10)).grid(row=0, column=4, padx=5)
        
        # === Поле для поиска ===
        search_frame = tk.Frame(self.root)
        search_frame.pack(pady=5)
        
        tk.Label(search_frame, text="🔍 Поиск:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.search_entry = tk.Entry(search_frame, width=50, font=("Arial", 10))
        self.search_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(search_frame, text="Найти", command=self.search, width=10, 
                  font=("Arial", 10)).pack(side=tk.LEFT)
        
        # === Таблица Treeview ===
        tree_frame = tk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Создаём скроллы
        scroll_y = tk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x = tk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Определяем колонки для Treeview
        columns_display = [col['name'] for col in self.columns]
        self.tree = ttk.Treeview(tree_frame, columns=columns_display, show="headings",
                                 yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)
        
        # Настраиваем заголовки и ширину колонок
        for col in self.columns:
            self.tree.heading(col['name'], text=col['label'])
            # Настройка ширины в зависимости от имени поля
            if col['name'] in ['название', 'ФИО', 'причина']:
                self.tree.column(col['name'], width=200, anchor="w")
            elif col['name'] in ['автор', 'адрес']:
                self.tree.column(col['name'], width=150, anchor="w")
            elif col['name'] in ['id_книги', 'id_читателя', 'id_выдачи', 'id_автора', 'id_штрафа']:
                self.tree.column(col['name'], width=60, anchor="center")
            elif col['name'] in ['год', 'сумма', 'количество_экземпляров', 'pages', 'статус']:
                self.tree.column(col['name'], width=80, anchor="center")
            elif 'дата' in col['name']:
                self.tree.column(col['name'], width=110, anchor="center")
            else:
                self.tree.column(col['name'], width=100, anchor="center")
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Привязываем событие выбора строки
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
    
    def refresh_table(self):
        """Обновить данные в таблице Treeview"""
        # Очищаем текущие данные
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        columns_names = [col['name'] for col in self.columns]
        query = f"SELECT {', '.join(columns_names)} FROM {self.current_table}"
        
        try:
            cursor.execute(query)
            rows = cursor.fetchall()
            for row in rows:
                # Пропускаем строки с NULL в первом поле (PK)
                if row[0] is not None:
                    self.tree.insert("", tk.END, values=row)
        except Error as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные: {e}")
        finally:
            cursor.close()
            conn.close()
    
    def search(self):
        """Поиск по всем текстовым полям"""
        keyword = self.search_entry.get().strip()
        if not keyword:
            self.refresh_table()
            return
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        
        # Находим текстовые поля
        text_columns = [col['name'] for col in self.columns 
                        if col['name'] not in ['id_книги', 'id_читателя', 'id_выдачи', 'id_автора', 'id_штрафа', 'год', 'сумма', 'количество_экземпляров', 'pages', 'статус']]
        
        if not text_columns:
            self.refresh_table()
            return
        
        # Формируем условие LIKE для всех текстовых колонок
        conditions = " OR ".join([f"{col} LIKE %s" for col in text_columns])
        query = f"SELECT * FROM {self.current_table} WHERE {conditions}"
        
        try:
            cursor.execute(query, tuple([f"%{keyword}%"] * len(text_columns)))
            rows = cursor.fetchall()
            
            # Очищаем таблицу
            for row in self.tree.get_children():
                self.tree.delete(row)
            
            # Заполняем результатами поиска
            for row in rows:
                if row[0] is not None:
                    self.tree.insert("", tk.END, values=row)
                
            if len(rows) == 0:
                messagebox.showinfo("Поиск", "Ничего не найдено")
        except Error as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            cursor.close()
            conn.close()
    
    def on_select(self, event):
        """При выборе строки в таблице — заполняем поля ввода"""
        selected = self.tree.selection()
        if not selected:
            return
        
        values = self.tree.item(selected[0])['values']
        
        idx = 0
        for col in self.columns:
            col_name = col['name']
            if col.get('pk') and col.get('auto_increment'):
                continue
            if col_name in self.entries:
                self.entries[col_name].delete(0, tk.END)
                if idx < len(values) and values[idx] is not None:
                    self.entries[col_name].insert(0, str(values[idx]))
                idx += 1
    
    def get_pk_name(self):
        """Вернуть имя первичного ключа"""
        for col in self.columns:
            if col.get('pk'):
                return col['name']
        return None
    
    def add_record(self):
        """Добавить новую запись"""
        # Собираем значения из полей ввода
        values = {}
        for col_name, entry in self.entries.items():
            val = entry.get().strip()
            if val == "":
                val = None
            values[col_name] = val
        
        # Проверяем обязательные поля
        for col in self.columns:
            col_name = col['name']
            if col.get('required') and col_name in self.entries:
                if not values[col_name]:
                    messagebox.showwarning("Ошибка", f"Поле '{col['label']}' обязательно для заполнения")
                    return
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        
        # Формируем INSERT-запрос
        columns_names = list(values.keys())
        placeholders = ", ".join(["%s"] * len(columns_names))
        query = f"INSERT INTO {self.current_table} ({', '.join(columns_names)}) VALUES ({placeholders})"
        
        try:
            cursor.execute(query, list(values.values()))
            conn.commit()
            messagebox.showinfo("Успех", "Запись добавлена")
            self.clear_entries()
            self.refresh_table()
        except Error as e:
            messagebox.showerror("Ошибка БД", str(e))
        finally:
            cursor.close()
            conn.close()
    
    def update_record(self):
        """Обновить выбранную запись"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите запись для обновления")
            return
        
        pk_name = self.get_pk_name()
        if not pk_name:
            return
        
        # Получаем ID выбранной записи
        values_current = self.tree.item(selected[0])['values']
        pk_index = [col['name'] for col in self.columns].index(pk_name)
        pk_value = values_current[pk_index]
        
        # Собираем новые значения из полей
        new_values = {}
        for col_name, entry in self.entries.items():
            val = entry.get().strip()
            if val == "":
                val = None
            new_values[col_name] = val
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        
        # Формируем UPDATE-запрос
        set_clause = ", ".join([f"{col} = %s" for col in new_values.keys()])
        query = f"UPDATE {self.current_table} SET {set_clause} WHERE {pk_name} = %s"
        
        try:
            params = list(new_values.values()) + [pk_value]
            cursor.execute(query, params)
            conn.commit()
            messagebox.showinfo("Успех", "Запись обновлена")
            self.refresh_table()
        except Error as e:
            messagebox.showerror("Ошибка БД", str(e))
        finally:
            cursor.close()
            conn.close()
    
    def delete_record(self):
        """Удалить выбранную запись"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите запись для удаления")
            return
        
        # Подтверждение удаления
        if not messagebox.askyesno("Подтверждение", "Вы уверены, что хотите удалить запись?"):
            return
        
        pk_name = self.get_pk_name()
        if not pk_name:
            return
        
        values = self.tree.item(selected[0])['values']
        pk_index = [col['name'] for col in self.columns].index(pk_name)
        pk_value = values[pk_index]
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        query = f"DELETE FROM {self.current_table} WHERE {pk_name} = %s"
        
        try:
            cursor.execute(query, (pk_value,))
            conn.commit()
            messagebox.showinfo("Успех", "Запись удалена")
            self.clear_entries()
            self.refresh_table()
        except Error as e:
            messagebox.showerror("Ошибка БД", str(e))
        finally:
            cursor.close()
            conn.close()
    
    def clear_entries(self):
        """Очистить все поля ввода"""
        for entry in self.entries.values():
            entry.delete(0, tk.END)

# ==================================================
# Запуск приложения
# ==================================================
def main():
    root = tk.Tk()
    app = DatabaseApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()