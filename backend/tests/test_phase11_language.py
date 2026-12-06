from app.ai.citizen_assistant import grounded_answer, normalize, rank_services

def test_hindi_greeting_response():
    result = grounded_answer("नमस्ते", [], language="hi")
    assert "नमस्ते" in result["answer"]
    assert result["sources"] == []

def test_hindi_help_response():
    result = grounded_answer("मदद", [], language="hi")
    assert "सेवाएँ" in result["answer"] or "सेवा" in result["answer"]

def test_unicode_normalization_keeps_hindi():
    assert "नमस्ते" in normalize("नमस्ते!")

def test_unicode_tokens_are_available_for_hindi_query():
    sample = [{"id": "1", "name": "आय प्रमाण पत्र", "short_description": "आय प्रमाण पत्र सेवा"}]
    ranked = rank_services("आय प्रमाण पत्र", sample)
    assert ranked

def test_empty_catalogue_hindi_fallback():
    result = grounded_answer("आय प्रमाण पत्र", [], language="hi")
    assert "अनुमान" in result["answer"]
