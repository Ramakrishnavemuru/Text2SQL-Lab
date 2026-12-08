from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / 'text2sql_qlora_results'
ADAPTER = Path(os.getenv('TEXT2SQL_ADAPTER_PATH', str(RESULTS / 'text2sql_adapter')))
BASE_MODEL = os.getenv('TEXT2SQL_BASE_MODEL', 'Qwen/Qwen2.5-1.5B-Instruct')
DEVICE = os.getenv('TEXT2SQL_DEVICE', 'auto').lower()
QUANTIZATION = os.getenv('TEXT2SQL_QUANTIZATION', 'auto').lower()
MAX_NEW_TOKENS = int(os.getenv('TEXT2SQL_MAX_NEW_TOKENS', '96'))
CPU_DTYPE = os.getenv('TEXT2SQL_CPU_DTYPE', 'float16').lower()
HF_CACHE_DIR = os.getenv('HF_HOME') or None
DB_PATH = Path(os.getenv('TEXT2SQL_DB_PATH', str(ROOT / 'backend' / 'demo.sqlite3')))
HISTORY_ENABLED = os.getenv('TEXT2SQL_SAVE_HISTORY', 'false').lower() == 'true'
FRONTEND_ORIGIN = os.getenv('TEXT2SQL_FRONTEND_ORIGIN', 'http://localhost:5173')
SYSTEM_PROMPT = ('You are an expert SQL generator. Generate a valid read-only SQL query for the supplied database schema. '
                 'Use only tables and columns present in the schema. Return SQL only. Do not include explanations or markdown.')
