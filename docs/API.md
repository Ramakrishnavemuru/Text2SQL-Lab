# API route reference

Routes below are extracted from the unchanged route decorators. Read the linked handler for validation, access checks and response details. Runtime schemas are authoritative where available.

| Method | Path | Handler |
| --- | --- | --- |
| `GET` | `/api/health` | [`health`](../backend/app/main.py#L55) |
| `GET` | `/api/model/info` | [`model_info`](../backend/app/main.py#L59) |
| `POST` | `/api/model/load` | [`model_load`](../backend/app/main.py#L63) |
| `POST` | `/api/generate` | [`generate`](../backend/app/main.py#L90) |
| `POST` | `/api/compare` | [`compare`](../backend/app/main.py#L96) |
| `GET` | `/api/evaluation` | [`get_evaluation`](../backend/app/main.py#L111) |
| `GET` | `/api/evaluation/examples` | [`get_examples`](../backend/app/main.py#L114) |
| `GET` | `/api/training` | [`get_training`](../backend/app/main.py#L117) |
| `GET` | `/api/assets/{name}` | [`get_asset`](../backend/app/main.py#L120) |
| `GET` | `/api/schemas` | [`schemas`](../backend/app/main.py#L129) |
| `POST` | `/api/sql/validate` | [`validate`](../backend/app/main.py#L133) |
| `POST` | `/api/sql/execute` | [`execute`](../backend/app/main.py#L140) |
| `GET` | `/api/history` | [`history`](../backend/app/main.py#L151) |
| `DELETE` | `/api/history/{item_id}` | [`delete_history`](../backend/app/main.py#L160) |
