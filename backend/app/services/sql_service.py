import re
import sqlite3
import time
from pathlib import Path

try:
    import sqlglot
    from sqlglot import exp
except ImportError:
    sqlglot = None
    exp = None

FORBIDDEN_NODES = ('Insert', 'Update', 'Delete', 'Drop', 'Create', 'Alter', 'Command', 'Attach', 'Detach', 'Pragma', 'Transaction', 'Into', 'Merge', 'Copy')
SAFE_FUNCTIONS = {'count','sum','avg','min','max','round','abs','coalesce','ifnull','nullif','lower','upper','length','substr','trim','ltrim','rtrim','date','datetime','strftime','julianday','total','group_concat','replace','printf','like'}


def clean_sql(raw: str) -> str:
    text = raw.strip()
    fenced = re.search(r'```(?:sql)?\s*(.*?)```', text, re.I | re.S)
    if fenced:
        text = fenced.group(1).strip()
    text = re.sub(r'^\s*(?:SQL\s*(?:query)?\s*:\s*)', '', text, flags=re.I)
    match = re.search(r'\b(?:WITH|SELECT)\b', text, re.I)
    if match:
        text = text[match.start():]
    if ';' in text:
        text = text[:text.find(';') + 1]
    return text.strip()


def validate_sql(sql: str) -> dict:
    if sqlglot is None:
        return {'is_valid_sql': False, 'is_safe': False, 'error': 'SQLGlot is not installed.'}
    try:
        statements = sqlglot.parse(sql, read='sqlite')
        if len(statements) != 1 or statements[0] is None:
            raise ValueError('Exactly one SQL statement is required.')
        tree = statements[0]
        if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
            raise ValueError('Only read-only SELECT queries are allowed.')
        if any(isinstance(node, tuple(getattr(exp, n) for n in FORBIDDEN_NODES if hasattr(exp, n))) for node in tree.walk()):
            raise ValueError('Unsafe SQL operation.')
        if not tree.find(exp.Select):
            raise ValueError('A SELECT query is required.')
        for node in tree.walk():
            if isinstance(node, exp.Anonymous) and node.name.lower() not in SAFE_FUNCTIONS:
                raise ValueError(f'Function {node.name} is not allowed in demo SQL.')
        return {'is_valid_sql': True, 'is_safe': True, 'error': None, 'normalized_sql': tree.sql(dialect='sqlite')}
    except Exception as exc:
        return {'is_valid_sql': False, 'is_safe': False, 'error': str(exc)}


def _read_only_connection(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError('Demo database is unavailable.')
    uri = f'file:{db_path.resolve()}?mode=ro'
    connection = sqlite3.connect(uri, uri=True, timeout=2)
    deadline = time.monotonic() + 2.0
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_RECURSIVE}
    def authorize(action, a, b, _db, _source):
        if action == sqlite3.SQLITE_FUNCTION:
            return sqlite3.SQLITE_OK if str(b or a).lower() in SAFE_FUNCTIONS else sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY
    connection.set_authorizer(authorize)
    connection.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 1000)
    return connection


def _schema_error(exc: sqlite3.Error) -> str:
    message = str(exc)
    for prefix, label in (('no such column: ', 'Column'), ('no such table: ', 'Table')):
        if message.lower().startswith(prefix):
            return f'{label} {message[len(prefix):]} is not available in the demo database schema.'
    return f'Demo schema check failed: {message}'


def validate_demo_query(sql: str, db_path: Path) -> dict:
    """Prepare a safe SELECT without executing it to resolve table and column names."""
    check = validate_sql(sql)
    if not check['is_safe']:
        return {'schema_valid': None, 'schema_error': None}
    connection = _read_only_connection(db_path)
    try:
        connection.execute('EXPLAIN ' + sql)
        return {'schema_valid': True, 'schema_error': None}
    except sqlite3.Error as exc:
        return {'schema_valid': False, 'schema_error': _schema_error(exc)}
    finally:
        connection.close()


def execute_sql(sql: str, db_path: Path, row_limit: int = 100) -> dict:
    check = validate_sql(sql)
    if not check['is_safe']:
        raise ValueError(check['error'])
    schema_check = validate_demo_query(sql, db_path)
    if schema_check['schema_valid'] is False:
        raise ValueError(schema_check['schema_error'])
    connection = _read_only_connection(db_path)
    try:
        cursor = connection.execute(sql)
        rows = cursor.fetchmany(row_limit + 1)
        return {'columns': [x[0] for x in cursor.description], 'rows': [list(x) for x in rows[:row_limit]], 'row_count': min(len(rows), row_limit), 'truncated': len(rows) > row_limit}
    finally:
        connection.close()
