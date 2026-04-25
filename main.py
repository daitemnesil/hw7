import getpass
import os
import sys
import logging
import psycopg2
from psycopg2 import Error, sql

# 6.7: Логирование (stdout + файл из переменной окружения)
log_path = os.getenv('DB_LOG_PATH')
handlers = [logging.StreamHandler(sys.stdout)]
if log_path:
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    handlers.append(logging.FileHandler(log_path))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', handlers=handlers)

# 7: Безопасность - Белые списки
ALLOWED_COLUMNS = {'id', 'name', 'price', 'category_id', 'full_name', 'email'}
ALLOWED_TABLES = {'categories', 'products', 'customers', 'orders'}

def get_connection():
    # Читаем параметры подключения из переменных окружения (п. 6.7, 6.10)
    host = os.getenv('DB_HOST', 'db')
    port = os.getenv('DB_PORT', '5432')
    database = os.getenv('DB_NAME', 'shop_db')
    
    username = input("Введите логин: ")
    password = getpass.getpass("Введите пароль: ")
    
    params = {
        'host': host,
        'port': port,
        'database': database,
        'user': username,
        'password': password
    }
    
    try:
        connection = psycopg2.connect(**params)
        logging.info(f"Пользователь {username} подключился.") 
        return connection
    except (Exception, Error) as error:
        logging.error(f"Ошибка подключения: {error}")
        print("Ошибка: Не удалось войти в систему.") 
        return None

# 6.1 просмотр 
def view_data(conn):
    t_list = ", ".join(sorted(ALLOWED_TABLES))
    table = input(f"Выберите таблицу ({t_list}): ")
    if table not in ALLOWED_TABLES: return print("Ошибка: Недопустимая таблица.")

    c_list = ", ".join(sorted(ALLOWED_COLUMNS))
    filters = [] # названия колонок
    values = []  # значения

    print("--- Настройка фильтров (нажмите Enter в поле колонки, чтобы закончить) ---")
    while True:
        col = input(f"Колонка для фильтрации ({c_list}): ")
        if not col: break # Если Enter-выходим из цикла ввода
        
        if col in ALLOWED_COLUMNS:
            val = input(f"Значение для {col}: ")
            filters.append(col)
            values.append(val)
        else:
            print("Ошибка: Запрещенная колонка!")

    try:
        with conn.cursor() as cur:
            # 6.1.1: Если фильтров нет
            if not filters:
                query = sql.SQL("SELECT * FROM {t}").format(t=sql.Identifier(table))
            else:
                # Генерируем WHERE часть: WHERE col1 = %s AND col2 = %s AND ...
                where_clause = sql.SQL(" AND ").join(
                    [sql.SQL("{c} = %s").format(c=sql.Identifier(f)) for f in filters]
                )
                query = sql.SQL("SELECT * FROM {t} WHERE {w}").format(
                    t=sql.Identifier(table),
                    w=where_clause
                )

            cur.execute(query, values)
            rows = cur.fetchall()

            if not rows: print("Записи не найдены.")
            for row in rows:
                if table == 'categories':
                    print(f"ID: {row[0]} | Категория: {row[1]}")
                    
                elif table == 'products':
                    print(f"ID: {row[0]} | Кат.ID: {row[1]} | Название: {row[2]} | Цена: {row[3]}")
                    
                elif table == 'customers':
                    print(f"ID: {row[0]} | Имя: {row[1]} | Email: {row[2]}")
                    
                elif table == 'orders':
                    print(f"ID: {row[0]} | Клиент ID: {row[1]} | Товар ID: {row[2]} | Дата: {row[3]}")
                    
                else:
                    print(row) 
            print("-" * 50)           
    except Exception as e:
        logging.error(f"SELECT Error: {e}")
        print("Произошла ошибка при получении данных.")

# 6.2 обновление
def update_data(conn):
    t_list = ", ".join(sorted(ALLOWED_TABLES))
    table = input(f"Таблица для обновления ({t_list}): ")
    if table not in ALLOWED_TABLES: return print("Ошибка.")

    c_list = ", ".join(sorted(ALLOWED_COLUMNS - {'id'})) # ID менять нельзя
    col = input(f"Какую колонку меняем ({c_list}): ")
    
    if col not in ALLOWED_COLUMNS or col == 'id':
        return print("Запрещено изменять это поле.")

    new_val = input(f"Введите новое значение для {col}: ")
    
    print("Режим: 1 - Одиночное по ID, 2 - Массовое (IN)")
    mode = input("> ")
    
    try:
        with conn.cursor() as cur:
            if mode == '1':
                rid = input("Введите ID записи: ")
                query = sql.SQL("UPDATE {t} SET {c} = %s WHERE id = %s").format(
                    t=sql.Identifier(table), c=sql.Identifier(col))
                cur.execute(query, (new_val, rid))
            else:
                ids = tuple(input("Введите список ID через запятую: ").split(','))
                query = sql.SQL("UPDATE {t} SET {c} = %s WHERE id IN %s").format(
                    t=sql.Identifier(table), c=sql.Identifier(col))
                cur.execute(query, (new_val, ids))
            conn.commit()
            print("Успешно обновлено.")
    except Exception as e:
        conn.rollback()
        logging.error(e)
        print("Ошибка при обновлении.")

# 6.3-6.4 вставка
def insert_data(conn):
    print("1 - Добавить ТОВАР (в существующую или новую категорию)")
    print("2 - Добавить КЛИЕНТА")
    print("3 - Массовая вставка КАТЕГОРИЙ")
    m = input("> ")
    
    try:
        with conn.cursor() as cur:
            if m == '1':
                # какие категории уже есть
                cur.execute("SELECT id, name FROM categories")
                cats = cur.fetchall()
                print("\nСуществующие категории:")
                for c in cats: print(f"ID: {c[0]} | Название: {c[1]}")
                
                cat_choice = input("\nВведите ID категории ИЛИ 'new', чтобы создать новую: ")
                
                if cat_choice.lower() == 'new':
                    new_cat = input("Название новой категории: ")
                    cur.execute("INSERT INTO categories (name) VALUES (%s) RETURNING id", (new_cat,))
                    c_id = cur.fetchone()[0]
                    print(f"Создана категория с ID: {c_id}")
                else:
                    c_id = int(cat_choice)

                p_name = input("Название товара: ")
                price = input("Цена: ")
                
                # 6.3.2 вставка в связанные таблицы
                cur.execute("INSERT INTO products (category_id, name, price) VALUES (%s, %s, %s)", 
                            (c_id, p_name, price))
                print(f"Товар '{p_name}' успешно добавлен в категорию {c_id}.")

            elif m == '2': # 6.3.1
                name = input("Имя клиента: ")
                email = input("Email: ")
                cur.execute("INSERT INTO customers (full_name, email) VALUES (%s, %s)", (name, email))
                print("Клиент добавлен.")

            elif m == '3': # 6.4.1
                names = input("Введите названия категорий через запятую: ").split(',')
                cur.executemany("INSERT INTO categories (name) VALUES (%s)", [(n.strip(),) for n in names])
                print("Категории добавлены.")
            
            conn.commit()
    except Exception as e:
        conn.rollback()
        logging.error(f"Ошибка вставки: {e}")
        print("Ошибка: Не удалось внести данные (возможно, отказ в доступе или неверный ID).")

def main():
    conn = get_connection()
    if not conn: return
    try:
        while True:
            cmd = input("\nМеню: 1-Списки, 2-Правка, 3-Добавить, 0-Выход: ")
            if cmd == '1': view_data(conn)
            elif cmd == '2': update_data(conn)
            elif cmd == '3': insert_data(conn)
            elif cmd == '0': break
    finally:
        conn.close()

if __name__ == "__main__":
    main()