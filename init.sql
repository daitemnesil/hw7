CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    category_id INTEGER REFERENCES categories(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    price DECIMAL(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(id) ON DELETE CASCADE,
    product_id INTEGER REFERENCES products(id) ON DELETE CASCADE,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- категории
INSERT INTO categories (name) VALUES 
('Clothes'), 
('Accessories') 
ON CONFLICT DO NOTHING;

-- товары
INSERT INTO products (category_id, name, price) VALUES 
(1, 'Dress', 5000.00), 
(1, 'Skirt', 1800.00),
(1, 'T-shirt', 1800.00),
(2, 'Bag', 1500.00),
(2, 'Belt', 1200.00)
ON CONFLICT DO NOTHING;

-- клиенты
INSERT INTO customers (full_name, email) VALUES 
('Anna Smith', 'anna@example.com'), 
('John Doe', 'john@example.com') 
ON CONFLICT DO NOTHING;

-- заказы
INSERT INTO orders (customer_id, product_id) VALUES 
(1, 1), 
(2, 3) 
ON CONFLICT DO NOTHING;

-- создание пользователя, если он не существует
DO $$ 
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = 'shop_user') THEN
      CREATE USER shop_user WITH PASSWORD 'user_pass';
   END IF;
END $$;

-- сброс всех текущих прав
REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM shop_user;

-- права только на подключ и просмотр (SELECT)
GRANT CONNECT ON DATABASE shop_db TO shop_user;
GRANT USAGE ON SCHEMA public TO shop_user;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO shop_user;
