from flask import Flask, render_template, request, redirect, url_for, session, flash
import psycopg2
from psycopg2 import sql
import os
import logging
from functools import wraps

app = Flask(__name__)
app.secret_key = 'simplekey123'

# Создаем папку для логов
os.makedirs('logs', exist_ok=True)

# Логирование неудачных попыток входа
logging.basicConfig(
    filename='logs/auth.log',
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)

# Белые списки 
ALLOWED_TABLES = {'categories', 'products', 'customers', 'orders'}
ALLOWED_COLUMNS = {'id', 'name', 'price', 'category_id', 'full_name', 'email'}

def get_db_connection(username=None, password=None):
    """Подключение к БД"""
    if username is None:
        username = session.get('db_user')
        password = session.get('db_pass')
    
    try:
        return psycopg2.connect(
            host=os.getenv('DB_HOST', 'db'),
            port=os.getenv('DB_PORT', '5432'),
            database=os.getenv('DB_NAME', 'shop_db'),
            user=username,
            password=password
        )
    except:
        return None

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# СТРАНИЦА ВХОДА
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection(username, password)
        if conn:
            conn.close()
            session['logged_in'] = True
            session['db_user'] = username
            session['db_pass'] = password
            return redirect(url_for('index'))
        else:
            # Логируем неудачную попытку
            logging.info(f"FAILED LOGIN | Username: {username}")
            flash('Ошибка входа: неверный логин или пароль', 'error')
    
    return render_template('login.html')

# ГЛАВНАЯ  
@app.route('/index')
@login_required
def index():
    return render_template('index.html', username=session.get('db_user'))

# ПРОСМОТР  
@app.route('/view')
@login_required
def view():
    conn = get_db_connection()
    if not conn:
        return redirect(url_for('login'))
    
    cur = conn.cursor()
    
    # Получаем список таблиц
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
    tables = [t[0] for t in cur.fetchall() if t[0] in ALLOWED_TABLES]
    
    # Выбранная таблица и фильтр
    table = request.args.get('table', tables[0] if tables else None)
    filter_col = request.args.get('filter_col', '')
    filter_val = request.args.get('filter_val', '')
    
    data = []
    columns = []
    
    if table:
        if filter_col and filter_col in ALLOWED_COLUMNS:
            query = sql.SQL("SELECT * FROM {} WHERE {} = %s").format(
                sql.Identifier(table), sql.Identifier(filter_col))
            cur.execute(query, (filter_val,))
        else:
            query = sql.SQL("SELECT * FROM {}").format(sql.Identifier(table))
            cur.execute(query)
        
        data = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
    
    cur.close()
    conn.close()
    
    return render_template('view.html', tables=tables, table=table, 
                          columns=columns, data=data, filter_col=filter_col, filter_val=filter_val)

# ДОБАВЛЕНИЕ ЗАПИСЕЙ 
@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    conn = get_db_connection()
    if not conn:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        table = request.form['table']
        cur = conn.cursor()
        
        try:
            if table == 'categories':
                cur.execute("INSERT INTO categories (name) VALUES (%s)", (request.form['name'],))
                flash('Категория добавлена!', 'success')
                
            elif table == 'products':
                cur.execute("INSERT INTO products (category_id, name, price) VALUES (%s, %s, %s)",
                           (request.form['category_id'], request.form['name'], request.form['price']))
                flash('Товар добавлен!', 'success')
                
            elif table == 'customers':
                cur.execute("INSERT INTO customers (full_name, email) VALUES (%s, %s)",
                           (request.form['full_name'], request.form['email']))
                flash('Клиент добавлен!', 'success')
                
            elif table == 'orders':
                cur.execute("INSERT INTO orders (customer_id, product_id) VALUES (%s, %s)",
                           (request.form['customer_id'], request.form['product_id']))
                flash('Заказ добавлен!', 'success')
            
            conn.commit()
        except Exception as e:
            conn.rollback()
            flash(f'Ошибка: {e}', 'error')
        finally:
            cur.close()
            conn.close()
        
        return redirect(url_for('add'))
    
    # GET - показываем форму с данными
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM categories")
    categories = cur.fetchall()
    cur.execute("SELECT id, name FROM products")
    products = cur.fetchall()
    cur.execute("SELECT id, full_name FROM customers")
    customers = cur.fetchall()
    cur.close()
    conn.close()
    
    return render_template('add.html', categories=categories, products=products, customers=customers)

# ОБНОВЛЕНИЕ ЗАПИСЕЙ 
@app.route('/update', methods=['GET', 'POST'])
@login_required
def update():
    if request.method == 'POST':
        conn = get_db_connection()
        if not conn:
            return redirect(url_for('login'))
        
        table = request.form['table']
        column = request.form['column']
        new_value = request.form['new_value']
        mode = request.form['mode']
        
        # Проверка безопасности
        if table not in ALLOWED_TABLES:
            flash('Недопустимая таблица', 'error')
            return redirect(url_for('update'))
        
        if column not in ALLOWED_COLUMNS or column == 'id':
            flash('Недопустимая колонка для обновления', 'error')
            return redirect(url_for('update'))
        
        cur = conn.cursor()
        try:
            if mode == 'single':
                record_id = request.form['id']
                query = sql.SQL("UPDATE {} SET {} = %s WHERE id = %s").format(
                    sql.Identifier(table), sql.Identifier(column))
                cur.execute(query, (new_value, record_id))
            else:
                ids = tuple(request.form['ids'].split(','))
                query = sql.SQL("UPDATE {} SET {} = %s WHERE id IN %s").format(
                    sql.Identifier(table), sql.Identifier(column))
                cur.execute(query, (new_value, ids))
            
            conn.commit()
            flash(f'Обновлено {cur.rowcount} записей', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Ошибка: {e}', 'error')
        finally:
            cur.close()
            conn.close()
        
        return redirect(url_for('update'))
    
    return render_template('update.html', tables=ALLOWED_TABLES)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)