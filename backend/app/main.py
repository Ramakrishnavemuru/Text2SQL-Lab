import asyncio
import logging
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, model_validator
from app import config
from app.services.demo_service import DDL, EXAMPLES, initialize
from app.services.evaluation_service import evaluation, examples, training
from app.services.model_service import service, ModelUnavailable
from app.services.sql_service import execute_sql, validate_sql, validate_demo_query

logging.basicConfig(level=logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()
    with sqlite3.connect(config.DB_PATH) as db:
        db.execute('CREATE TABLE IF NOT EXISTS query_history (id INTEGER PRIMARY KEY, question TEXT NOT NULL, schema_text TEXT NOT NULL, model_type TEXT NOT NULL, sql TEXT NOT NULL, latency_ms REAL NOT NULL, is_valid_sql INTEGER NOT NULL, created_at TEXT NOT NULL)')
    yield

app = FastAPI(title='Text2SQL Lab API', version='1.0.0', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[config.FRONTEND_ORIGIN], allow_methods=['GET','POST','DELETE'], allow_headers=['Content-Type'])

@app.exception_handler(Exception)
async def unexpected_error(_request: Request, exc: Exception):
    logging.exception('Unhandled API error', exc_info=exc)
    return JSONResponse(status_code=500, content={'detail': 'Internal server error. See backend logs.'})

class Prompt(BaseModel):
    question: str = Field(min_length=1, max_length=3000)
    schema_text: str = Field(min_length=1, max_length=16000)

    @model_validator(mode='before')
    @classmethod
    def accept_schema(cls, data):
        if isinstance(data, dict) and 'schema' in data:
            return {**data, 'schema_text': data['schema']}
        return data

class Generate(Prompt):
    model_type: str = Field(pattern='^(base|finetuned)$')

class SQLInput(BaseModel):
    sql: str = Field(min_length=1, max_length=16000)
    schema_id: str | None = None

class Execute(SQLInput):
    schema_id: str

@app.get('/api/health')
def health():
    return {'status': 'ok', 'model': service.info(), 'history_enabled': config.HISTORY_ENABLED}

@app.get('/api/model/info')
def model_info():
    return {**service.info(), 'evaluation_available': evaluation()['available']}

@app.post('/api/model/load')
async def model_load():
    try:
        await asyncio.to_thread(service.load_guarded)
        return service.info()
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc))

async def _generate(question, schema, mode):
    try:
        result = await asyncio.to_thread(service.generate, question, schema, mode)
        if schema.strip() == DDL.strip() and result['is_safe']:
            result.update(await asyncio.to_thread(validate_demo_query, result['sql'], config.DB_PATH))
        return result
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc))
    except ValueError as exc:
        raise HTTPException(400, str(exc))


def _save(question, schema, result):
    if not config.HISTORY_ENABLED:
        return
    with sqlite3.connect(config.DB_PATH) as db:
        db.execute('INSERT INTO query_history (question,schema_text,model_type,sql,latency_ms,is_valid_sql,created_at) VALUES (?,?,?,?,?,?,?)',
                   (question, schema, result['model_type'], result['sql'], result['latency_ms'], int(result['is_valid_sql']), datetime.now(timezone.utc).isoformat()))

@app.post('/api/generate')
async def generate(body: Generate):
    result = await _generate(body.question, body.schema_text, body.model_type)
    await asyncio.to_thread(_save, body.question, body.schema_text, result)
    return result

@app.post('/api/compare')
async def compare(body: Prompt):
    results = {}
    for mode, key in [('base','before'),('finetuned','after')]:
        try:
            result = await _generate(body.question, body.schema_text, mode)
            results[key] = result
            await asyncio.to_thread(_save, body.question, body.schema_text, result)
        except HTTPException as exc:
            results[key] = {'error': exc.detail, 'model_type': mode}
        except Exception as exc:
            logging.exception('Inference failed for %s', mode)
            results[key] = {'error': str(exc), 'model_type': mode}
    return {'question': body.question, **results}

@app.get('/api/evaluation')
def get_evaluation(): return evaluation()

@app.get('/api/evaluation/examples')
def get_examples(): return {'examples': examples()}

@app.get('/api/training')
def get_training(): return training()

@app.get('/api/assets/{name}')
def get_asset(name: str):
    if name not in ('training_loss.png','comparison_chart.png'):
        raise HTTPException(404, 'Unknown asset')
    path = config.RESULTS / name
    if not path.is_file():
        raise HTTPException(404, 'Asset unavailable')
    return FileResponse(path)

@app.get('/api/schemas')
def schemas():
    return {'schemas': [{'id': 'demo', 'name': 'Demo business database', 'schema': DDL, 'questions': EXAMPLES}]}

@app.post('/api/sql/validate')
def validate(body: SQLInput):
    result = validate_sql(body.sql)
    if body.schema_id == 'demo' and result['is_safe']:
        result.update(validate_demo_query(body.sql, config.DB_PATH))
    return result

@app.post('/api/sql/execute')
def execute(body: Execute):
    if body.schema_id != 'demo':
        raise HTTPException(403, 'Execution is available only for the demo database schema.')
    try:
        return execute_sql(body.sql, config.DB_PATH)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except sqlite3.Error as exc:
        raise HTTPException(400, f'SQL execution failed: {exc}')

@app.get('/api/history')
def history():
    if not config.HISTORY_ENABLED:
        return {'enabled': False, 'items': []}
    with sqlite3.connect(config.DB_PATH) as db:
        db.row_factory = sqlite3.Row
        items = [dict(x) for x in db.execute('SELECT * FROM query_history ORDER BY id DESC LIMIT 100')]
    return {'enabled': True, 'items': items}

@app.delete('/api/history/{item_id}')
def delete_history(item_id: int):
    if not config.HISTORY_ENABLED:
        raise HTTPException(403, 'History is disabled.')
    with sqlite3.connect(config.DB_PATH) as db:
        cursor = db.execute('DELETE FROM query_history WHERE id=?', (item_id,))
    if cursor.rowcount == 0:
        raise HTTPException(404, 'History item not found.')
    return {'deleted': True}
