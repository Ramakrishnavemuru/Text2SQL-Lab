import pytest
from app.services.sql_service import clean_sql, validate_sql, execute_sql
from app.services.demo_service import initialize
from app.config import DB_PATH

def test_clean_sql():
    assert clean_sql('Here is SQL:\n```sql\nSELECT * FROM employees;\n```') == 'SELECT * FROM employees;'

@pytest.mark.parametrize('sql', ['DELETE FROM employees','DROP TABLE employees','SELECT 1; DELETE FROM employees','PRAGMA table_info(employees)','WITH x AS (DELETE FROM employees) SELECT * FROM x'])
def test_reject_unsafe(sql):
    assert not validate_sql(sql)['is_safe']

def test_read_only_execution():
    initialize()
    result=execute_sql('SELECT name FROM employees ORDER BY id',DB_PATH)
    assert result['rows'][0][0]=='Asha Rao'
    with pytest.raises(ValueError):
        execute_sql('UPDATE employees SET salary=0',DB_PATH)

def test_safe_aggregate_and_function_denial():
    initialize()
    assert execute_sql('SELECT count(*) FROM employees', DB_PATH)['rows'][0][0] == 6
    with pytest.raises(Exception):
        execute_sql("SELECT load_extension('nonexistent')", DB_PATH)

def test_demo_schema_check_catches_model_hallucination():
    from app.services.sql_service import validate_demo_query
    initialize()
    bad = 'SELECT T2.category FROM customers AS T2'
    check = validate_demo_query(bad, DB_PATH)
    assert check['schema_valid'] is False
    assert 'T2.category' in check['schema_error']
    with pytest.raises(ValueError, match='T2.category'):
        execute_sql(bad, DB_PATH)
    assert validate_demo_query('SELECT name FROM products', DB_PATH)['schema_valid'] is True

def test_reported_prediction_is_rejected_before_execution():
    from app.services.sql_service import validate_demo_query
    query = '''SELECT T3.name FROM (
      SELECT T2.category, T2.price, COUNT(*) AS quantity
      FROM orders AS T1 JOIN customers AS T2 ON T1.customer_id = T2.id
      JOIN products AS T3 ON T1.product_id = T3.id
      GROUP BY T2.category ORDER BY quantity DESC LIMIT 5
    ) AS subquery'''
    assert validate_sql(query)['is_valid_sql'] is True
    result = validate_demo_query(query, DB_PATH)
    assert result['schema_valid'] is False
    assert 'T2.category' in result['schema_error']
