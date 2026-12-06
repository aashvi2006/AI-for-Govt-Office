"""Document processing pipeline with Phase 12 bounded hash-based caching and telemetry."""
import time
from app.ai.classification import classify, classify_extracted
from app.ai.vault_review import review_document
from app.ai.ocr_v2 import process_document
from app.ai.extraction_v2 import extract_structured_v2, PROMPT_VERSION
from app.ai.rules_engine import evaluate_rules
from app.ai.operations import document_sha256, ocr_key, extraction_key, get_ocr_cache, put_ocr_cache, get_extraction_cache, put_extraction_cache, record_pipeline


def run_document_pipeline(document, api_key=None, model='gemini-3.5-flash-lite'):
    start = time.perf_counter()
    ocr_elapsed = 0
    extract_elapsed = 0
    failed = False
    ai_call = False
    ai_failed = False
    content_hash = None
    try:
        content_hash = document_sha256(document.file_path)
        okey = ocr_key(content_hash, document.mime_type, "eng", "ocr-v3-vault")
        ocr = get_ocr_cache(okey)
        if ocr is None:
            t = time.perf_counter()
            ocr = process_document(document.file_path, document.mime_type)
            ocr_elapsed = (time.perf_counter()-t)*1000
            if ocr.get("status") == "completed":
                put_ocr_cache(okey, ocr)
        text = ocr.get('text', '')
        classification = classify(text, document.document_type)
        extraction_type = classification.get('predicted') or document.document_type
        ekey = extraction_key(content_hash, extraction_type, model, PROMPT_VERSION)
        extraction = get_extraction_cache(ekey)
        if extraction is None:
            ai_call = bool(api_key and text.strip())
            t = time.perf_counter()
            extraction = extract_structured_v2(text, extraction_type, api_key, model)
            extract_elapsed = (time.perf_counter()-t)*1000
            if extraction.get("status") == "validated":
                put_extraction_cache(ekey, extraction)
        classification = classify_extracted(text, document.document_type, extraction.get('field_details', {}))
        ai_failed = extraction.get('status') != 'validated'
        for detail in extraction.get('field_details', {}).values():
            detail['pages'] = [pg['page'] for pg in ocr.get('pages', []) if detail.get('evidence') and detail['evidence'] in pg.get('text', '')]
        failed = ocr.get("status") in ("failed", "partial") or ai_failed
        result = {
            'classification': classification,
            'schema_version': extraction.get('schema_version'),
            'token_usage': extraction.get('token_usage'),
            'ocr_text': text,
            'ocr_engine': ocr.get('engine', 'ocr_v2'),
            'ocr_status': ocr.get('status', 'failed'),
            'ocr_pages': ocr.get('pages', []),
            'ocr_flags': ocr.get('flags', []),
            'ocr_error': ocr.get('error'),
            'fields': extraction.get('fields', {}),
            'field_details': extraction.get('field_details', {}),
            'extraction_status': extraction.get('status'),
            'prompt_version': extraction.get('prompt_version'),
            'notes': extraction.get('notes', ''),
            'document_hash': content_hash,
            'document_hash_prefix': content_hash[:12],
            'model_version': model,
            'ocr_latency_ms': round(ocr_elapsed, 2),
            'extraction_latency_ms': round(extract_elapsed, 2)
        }
        result["feedback"] = review_document(result)
        record_pipeline(
            total_ms=(time.perf_counter()-start)*1000,
            ocr_ms=ocr_elapsed,
            extraction_ms=extract_elapsed,
            failed=failed,
            ai_call=ai_call,
            ai_failed=ai_failed,
            document_hash=content_hash,
            document_type=document.document_type,
            model=model,
            prompt_version=extraction.get('prompt_version'),
            ocr_status=ocr.get('status'),
            extraction_status=extraction.get('status')
        )
        return result
    except Exception as exc:
        failed = True
        record_pipeline(
            total_ms=(time.perf_counter()-start)*1000,
            ocr_ms=ocr_elapsed,
            extraction_ms=extract_elapsed,
            failed=True,
            document_hash=content_hash,
            document_type=getattr(document, "document_type", None),
            model=model,
            prompt_version=PROMPT_VERSION
        )
        raise

def run_rules(form_data, rules):
    return evaluate_rules(form_data, rules)
