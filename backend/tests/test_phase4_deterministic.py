from app.ai.deterministic_verification import canonical, normalize, compare_sources

def test_aliases_and_normalization():
    assert canonical('Applicant Name') == 'full_name'
    assert normalize('  A.B.  Kumar ', 'full_name') == 'a b kumar'

def test_detect_form_document_mismatch():
    docs = [{
        'documentType': 'PAN',
        'documentId': '1',
        'fields': {'full_name': 'Rahul Kumar'},
        'fieldDetails': {'full_name': {'confidence': 0.9, 'evidence_valid': True}}
    }]
    findings, score, meta = compare_sources({'full_name': 'Rohit Kumar'}, docs)
    assert len(findings) == 1
    assert findings[0]['type'] == 'consistency_check'
    assert meta['discrepancies'] == 1
    assert score == 0

def test_low_confidence_ignored_and_match_passes():
    docs = [
      {
          'documentType': 'PAN',
          'documentId': '1',
          'fields': {'full_name': 'Rahul Kumar'},
          'fieldDetails': {'full_name': {'confidence': 0.9, 'evidence_valid': True}}
      },
      {
          'documentType': 'Identity',
          'documentId': '2',
          'fields': {'full_name': 'Rahul Kumar'},
          'fieldDetails': {'full_name': {'confidence': 0.4, 'evidence_valid': True}}
      },
    ]
    findings, score, meta = compare_sources({'full_name': 'Rahul Kumar'}, docs)
    assert findings == []
    assert score == 100
    assert meta['comparisons'] == 1
