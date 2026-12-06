import hashlib, tempfile
from pathlib import Path
from app.ai.operations import document_sha256, ocr_key, extraction_key, get_ocr_cache, put_ocr_cache, get_extraction_cache, put_extraction_cache, snapshot


def test_sha256_and_key_stability(tmp_path):
    f = tmp_path/'synthetic.txt'
    f.write_bytes(b'fictional sample')
    assert document_sha256(str(f)) == hashlib.sha256(b'fictional sample').hexdigest()
    assert ocr_key('abc', 'application/pdf', 'eng') == ocr_key('abc', 'application/pdf', 'eng')
    assert extraction_key('abc', 'identity', 'model-a', 'prompt-1') != extraction_key('abc', 'identity', 'model-a', 'prompt-2')


def test_ocr_cache_roundtrip_and_copy():
    key = 'phase12-test-ocr-key'
    value = {'text': 'SYNTHETIC ONLY', 'status': 'completed', 'pages': [{'page': 1}]}
    put_ocr_cache(key, value)
    cached = get_ocr_cache(key)
    assert cached == value and cached is not value
    cached['text'] = 'mutated'
    assert get_ocr_cache(key)['text'] == 'SYNTHETIC ONLY'


def test_extraction_cache_roundtrip():
    key = 'phase12-test-extract-key'
    value = {'fields': {'name': 'Synthetic'}, 'status': 'validated'}
    put_extraction_cache(key, value)
    assert get_extraction_cache(key) == value


def test_metrics_shape_and_no_content_events():
    result = snapshot()
    assert 'pipeline_runs' in result and 'average_total_latency_ms' in result
    assert 'ocr_cache_entries' in result and 'recent_events' in result
    assert all('ocr_text' not in e and 'field_value' not in e for e in result['recent_events'])


def test_pipeline_cache_reuses_successful_results(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import app.ai.pipeline as pipeline
    f = tmp_path/'doc.pdf'
    f.write_bytes(b'cache test payload')
    doc = SimpleNamespace(file_path=str(f), mime_type='application/pdf', document_type='identity')
    fake_ocr = {
        'text': 'synthetic OCR',
        'status': 'completed',
        'pages': [],
        'engine': 'test',
        'flags': []
    }
    fake_extract = {
        'fields': {'name': 'Synthetic'},
        'field_details': {},
        'status': 'validated',
        'prompt_version': 'test-v1',
        'notes': 'test'
    }
    calls = {'ocr': 0, 'extract': 0}
    def ocr(*args, **kwargs):
        calls['ocr'] += 1
        return fake_ocr
    def extract(*args, **kwargs):
        calls['extract'] += 1
        return fake_extract
    monkeypatch.setattr(pipeline, 'process_document', ocr)
    monkeypatch.setattr(pipeline, 'extract_structured_v2', extract)
    first = pipeline.run_document_pipeline(doc, api_key='fake-key', model='test-model')
    second = pipeline.run_document_pipeline(doc, api_key='fake-key', model='test-model')
    assert first['fields'] == second['fields']
    assert calls == {'ocr': 1, 'extract': 1}
    assert second['document_hash_prefix']
