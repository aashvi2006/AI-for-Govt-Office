"""Phase 12 operational telemetry and bounded, process-local document result caches.

Sensitive OCR/extraction payloads are held only in a bounded process-memory cache,
never written to telemetry or persistent cache storage. Keys use content SHA-256.
"""
from __future__ import annotations
import hashlib, json, logging, threading, time
from collections import OrderedDict, defaultdict
from typing import Any

logger=logging.getLogger("jansahayak.operations")
_lock=threading.RLock()
_CACHE_MAX=64
_ocr_cache: OrderedDict[str,dict]=OrderedDict()
_extract_cache: OrderedDict[str,dict]=OrderedDict()
_metrics={
    "pipeline_runs":0,
    "ocr_cache_hits":0,
    "ocr_cache_misses":0,
    "extraction_cache_hits":0,
    "extraction_cache_misses":0,
    "pipeline_failures":0,
    "total_latency_ms":0,
    "ocr_latency_ms":0,
    "extraction_latency_ms":0,
    "ai_calls":0,
    "ai_failures":0
}
_events=[]


def document_sha256(path:str)->str:
    digest=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            digest.update(chunk)
    return digest.hexdigest()


def ocr_key(content_hash:str,mime_type:str,language:str,ocr_version:str="ocr-v2") -> str:
    return hashlib.sha256(f"{content_hash}|{mime_type}|{language}|{ocr_version}".encode()).hexdigest()


def extraction_key(content_hash:str,document_type:str,model:str,prompt_version:str)->str:
    return hashlib.sha256(f"{content_hash}|{document_type}|{model}|{prompt_version}".encode()).hexdigest()


def _cache_get(cache,key,metric):
    with _lock:
        value=cache.get(key)
        if value is None:
            _metrics[metric.replace("hits","misses")]+=1
            return None
        cache.move_to_end(key)
        _metrics[metric]+=1
        return json.loads(json.dumps(value))


def _cache_put(cache,key,value):
    with _lock:
        cache[key]=json.loads(json.dumps(value,default=str))
        cache.move_to_end(key)
        while len(cache)>_CACHE_MAX:
            cache.popitem(last=False)


def get_ocr_cache(key):
    return _cache_get(_ocr_cache,key,"ocr_cache_hits")
def put_ocr_cache(key,value):
    _cache_put(_ocr_cache,key,value)
def get_extraction_cache(key):
    return _cache_get(_extract_cache,key,"extraction_cache_hits")
def put_extraction_cache(key,value):
    _cache_put(_extract_cache,key,value)


def record_pipeline(
    *,
    total_ms,
    ocr_ms,
    extraction_ms,
    failed=False,
    ai_call=False,
    ai_failed=False,
    document_hash=None,
    document_type=None,
    model=None,
    prompt_version=None,
    ocr_status=None,
    extraction_status=None
):
    with _lock:
        _metrics["pipeline_runs"]+=1
        _metrics["total_latency_ms"]+=int(total_ms)
        _metrics["ocr_latency_ms"]+=int(ocr_ms)
        _metrics["extraction_latency_ms"]+=int(extraction_ms)
        if failed:
            _metrics["pipeline_failures"]+=1
        if ai_call:
            _metrics["ai_calls"]+=1
        if ai_failed:
            _metrics["ai_failures"]+=1
        # Operational event contains identifiers/metadata only; never OCR text, field values or document content.
        _events.append({
            "time":time.time(),
            "hash_prefix":(document_hash or "")[:12],
            "document_type":document_type,
            "model":model,
            "prompt_version":prompt_version,
            "ocr_status":ocr_status,
            "extraction_status":extraction_status,
            "total_ms":int(total_ms),
            "ocr_ms":int(ocr_ms),
            "extraction_ms":int(extraction_ms),
            "failed":bool(failed)
        })
        if len(_events)>500:
            _events.pop(0)
    logger.info(
        "document_pipeline outcome=%s doc_hash_prefix=%s type=%s model=%s prompt=%s latency_ms=%s ocr_ms=%s extraction_ms=%s",
        "failure" if failed else "completed",
        (document_hash or "")[:12],
        document_type,
        model,
        prompt_version,
        int(total_ms),
        int(ocr_ms),
        int(extraction_ms)
    )


def snapshot():
    with _lock:
        result=dict(_metrics)
        result.update({
            "average_total_latency_ms":round(
                result["total_latency_ms"]/result["pipeline_runs"],
                2
            ) if result["pipeline_runs"] else 0,
            "average_ocr_latency_ms":round(
                result["ocr_latency_ms"]/result["pipeline_runs"],
                2
            ) if result["pipeline_runs"] else 0,
            "average_extraction_latency_ms":round(
                result["extraction_latency_ms"]/result["pipeline_runs"],
                2
            ) if result["pipeline_runs"] else 0,
            "ocr_cache_entries":len(_ocr_cache),
            "extraction_cache_entries":len(_extract_cache),
            "recent_events":json.loads(json.dumps(_events[-50:]))
        })
        return result
