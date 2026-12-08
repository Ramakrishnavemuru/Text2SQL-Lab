import csv
import json
from pathlib import Path
from app.config import RESULTS, ADAPTER


def _json(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def evaluation() -> dict:
    metrics = _json(RESULTS / 'metrics.json')
    return {'metrics': metrics, 'available': bool(metrics), 'methodology': 'Recorded normalized exact match and SQL parse validity from the supplied evaluation artifacts; no execution accuracy was recorded.', 'charts': {'comparison': (RESULTS / 'comparison_chart.png').exists()}}


def examples() -> list[dict]:
    path = RESULTS / 'before_vs_after_predictions.csv'
    if not path.exists():
        return []
    with path.open(newline='', encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for key in ('before_valid', 'after_valid', 'before_exact_match', 'after_exact_match'):
            row[key] = row.get(key, '').lower() == 'true'
    return rows


def training() -> dict:
    config = _json(ADAPTER / 'adapter_config.json')
    return {'adapter_config': config, 'training_history': [], 'training_loss_image_available': (RESULTS / 'training_loss.png').exists(), 'limitations': 'Training arguments, dataset sizes, numeric loss history, and validation loss were not exported.'}
