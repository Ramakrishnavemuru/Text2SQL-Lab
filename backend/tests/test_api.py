import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.model_service import service

@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client

def test_health_and_artifacts(client):
    health = client.get('/api/health')
    assert health.status_code == 200
    assert health.json()['model']['adapter_available']
    metrics = client.get('/api/evaluation').json()['metrics']
    assert metrics['total_test_examples'] == 30
    assert len(client.get('/api/evaluation/examples').json()['examples']) == 30
    assert client.get('/api/training').json()['adapter_config']['r'] == 16

def test_request_validation(client):
    assert client.post('/api/generate',json={'question':'','schema':'x','model_type':'base'}).status_code == 422
    assert client.post('/api/generate',json={'question':'q','schema':'s','model_type':'invented'}).status_code == 422

def test_missing_model(client, monkeypatch):
    def unavailable(*args, **kwargs):
        from app.services.model_service import ModelUnavailable
        raise ModelUnavailable('Unavailable for test')
    monkeypatch.setattr(service, 'generate', unavailable)
    response=client.post('/api/generate',json={'question':'q','schema':'s','model_type':'base'})
    assert response.status_code == 503
    assert 'Unavailable' in response.json()['detail']

def test_compare_preserves_partial_failure(client, monkeypatch):
    def fake(_question,_schema,mode):
        if mode == 'base':
            from app.services.model_service import ModelUnavailable
            raise ModelUnavailable('base failed')
        return {'sql':'SELECT 1','model_type':mode,'latency_ms':1,'is_valid_sql':True}
    monkeypatch.setattr(service, 'generate', fake)
    response=client.post('/api/compare',json={'question':'q','schema':'s'})
    assert response.status_code == 200
    assert response.json()['before']['error']=='base failed'
    assert response.json()['after']['sql']=='SELECT 1'

def test_generated_sql_reports_demo_schema_mismatch(client, monkeypatch):
    from app.services.demo_service import DDL
    monkeypatch.setattr(service, 'generate', lambda *_args: {
        'sql': 'SELECT T2.category FROM customers AS T2',
        'model_type': 'finetuned', 'latency_ms': 1,
        'is_valid_sql': True, 'is_safe': True, 'error': None,
    })
    result = client.post('/api/generate', json={
        'question': 'List categories', 'schema': DDL, 'model_type': 'finetuned',
    }).json()
    assert result['is_valid_sql'] is True
    assert result['schema_valid'] is False
    assert 'T2.category' in result['schema_error']
    validation = client.post('/api/sql/validate', json={
        'sql': result['sql'], 'schema_id': 'demo',
    }).json()
    assert validation['schema_valid'] is False
