import sqlite3
from app.config import DB_PATH

DDL = '''CREATE TABLE departments (id INTEGER PRIMARY KEY, department_name TEXT, location TEXT);
CREATE TABLE employees (id INTEGER PRIMARY KEY, name TEXT, department_id INTEGER, salary REAL, hire_date TEXT);
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, total_amount REAL);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL);'''
EXAMPLES = [
    'Show employees earning above 50000.', 'Find the highest-paid employee.',
    'Count employees in each department.', 'Calculate average salary by department.',
    'Show customers who placed more than three orders.', 'Find the top five products by price.',
    'Show total order amount for each customer.'
]

def initialize() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as db:
        db.executescript(DDL.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS '))
        if db.execute('SELECT COUNT(*) FROM departments').fetchone()[0]:
            return
        db.executemany('INSERT INTO departments VALUES (?,?,?)', [(1,'Engineering','Bengaluru'),(2,'Sales','Mumbai'),(3,'Operations','Delhi')])
        db.executemany('INSERT INTO employees VALUES (?,?,?,?,?)', [(1,'Asha Rao',1,82000,'2021-04-12'),(2,'Vikram Shah',1,96000,'2020-02-03'),(3,'Meera Iyer',2,61000,'2022-07-18'),(4,'Arjun Patel',2,48000,'2023-01-09'),(5,'Neha Singh',3,57000,'2021-11-20'),(6,'Rohan Das',3,45000,'2024-03-14')])
        db.executemany('INSERT INTO customers VALUES (?,?,?)', [(1,'Acme Co','Pune'),(2,'Northwind','Chennai'),(3,'Bluebird','Jaipur')])
        db.executemany('INSERT INTO orders VALUES (?,?,?,?)', [(1,1,'2025-01-10',250.0),(2,1,'2025-02-10',480.0),(3,1,'2025-03-10',125.0),(4,1,'2025-04-10',310.0),(5,2,'2025-02-11',710.0),(6,3,'2025-03-12',95.0)])
        db.executemany('INSERT INTO products VALUES (?,?,?,?)', [(1,'Laptop','Electronics',1200),(2,'Monitor','Electronics',340),(3,'Desk','Furniture',260),(4,'Chair','Furniture',180),(5,'Keyboard','Electronics',90),(6,'Lamp','Home',45)])
