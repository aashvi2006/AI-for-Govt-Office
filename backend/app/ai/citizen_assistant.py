"""Retrieval-grounded citizen assistant with conversational and catalogue intents."""
from __future__ import annotations
import re
from typing import Any

STOP = {
    "what",
    "how",
    "where",
    "when",
    "can",
    "could",
    "would",
    "please",
    "tell",
    "me",
    "about",
    "the",
    "a",
    "an",
    "is",
    "are",
    "for",
    "to",
    "of",
    "my",
    "your",
    "i",
    "do",
    "does",
    "get",
    "need",
    "required",
    "documents",
    "document",
    "service",
    "services",
    "application",
    "apply",
    "show",
    "list",
    "available",
    "want",
    "know",
    "which",
    "this",
    "that",
    "it",
    "there",
    "any",
    "all",
    "information",
    "info"
}


def normalize(text: str) -> str:
    return re.sub(r"[^\w\s\u0900-\u097f]", " ", (text or "").lower(), flags=re.UNICODE).strip()


def tokens(text: str) -> set[str]:
    return {x for x in re.findall(
        r"[\w]+",
        (text or "").lower(),
        flags=re.UNICODE
    ) if x not in STOP and len(x) > 1}


def rank_services(question: str, services: list[dict[str, Any]]) -> list[dict[str, Any]]:
    q = tokens(question)
    if not q:
        return []
    scored = []
    for s in services:
        corpus = " ".join(str(s.get(k) or "") for k in (
            "name",
            "code",
            "department",
            "category",
            "short_description",
            "full_description",
            "eligibility_summary"
        ))
        corpus += " " + " ".join(str(r.get(k) or "") for r in (s.get("requirements") or []) for k in ("title", "description", "document_type"))
        service_tokens = tokens(corpus)
        match = len(q & service_tokens)
        # Normalize to overlap proportion and reward service-name/code matches.
        name_tokens = tokens(str(s.get("name") or "") + " " + str(s.get("code") or ""))
        score = (match / max(1, len(q))) + (0.8 if q & name_tokens else 0)
        if match:
            scored.append((score, match, s))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    # Avoid returning unrelated catalogue records for one weak common-word hit.
    return [s for score, match, s in scored if match >= 1][:4]


def grounded_answer(
    question: str,
    service_records: list[dict[str, Any]],
    application_record: dict[str, Any] | None=None,
    language: str="en"
) -> dict[str, Any]:
    q = (question or "").strip()
    if not q:
        return {
            "answer": "Please ask a question about a government service or your application.",
            "sources": [],
            "grounded": True
        }
    normalized = normalize(q)
    greetings = {
        "नमस्ते",
        "नमस्कार",
        "hi",
        "hello",
        "hey",
        "hii",
        "hiii",
        "helo",
        "good morning",
        "good afternoon",
        "good evening",
        "namaste",
        "namaskar",
        "yo"
    }
    thanks = {"thanks", "thank you", "thankyou", "thx", "thanks a lot", "thank u", "ty"}
    if normalized in greetings or re.fullmatch(
        r"(hi|hey|hello|hii|hiii|helo)\s+(there|jansahayak)?",
        normalized
    ):
        greeting = "नमस्ते! मैं जनसहायक हूँ। मैं सरकारी सेवाओं, सूचीबद्ध पात्रता और आवश्यक दस्तावेज़ों, आवेदन प्रक्रिया तथा आपके आवेदन की स्थिति समझने में मदद कर सकता हूँ। आप किस विषय में सहायता चाहते हैं?" if language == "hi" else "Hello! I'm JanSahayak, your government-services assistant. I can help you find services, understand listed eligibility and required documents, explain application steps, or check the status and document requests of one of your applications. What would you like help with?"
        return {"answer": greeting, "sources": [], "grounded": True}
    if language == "hi" and normalized in thanks:
        return {
            "answer": "आपका स्वागत है! सरकारी सेवा या आवेदन के बारे में सहायता चाहिए तो पूछें।",
            "sources": [],
            "grounded": True
        }
    if normalized in thanks:
        return {
            "answer": "You're welcome! If you need help with a government service or one of your applications, just ask.",
            "sources": [],
            "grounded": True
        }
    if language == "hi" and normalized in {
        "help",
        "मदद",
        "क्या कर सकते हो",
        "क्या कर सकते हैं",
        "आप क्या कर सकते हैं"
    }:
        return {
            "answer": "मैं उपलब्ध सरकारी सेवाएँ खोजने, सूचीबद्ध पात्रता/शुल्क/समय और दस्तावेज़ समझने, आवेदन प्रक्रिया बताने तथा (ऊपर आवेदन चुनने पर) आपके आवेदन की दर्ज स्थिति या अधिकारी द्वारा मांगे गए सुधार देखने में मदद कर सकता हूँ। मैं केवल पोर्टल में उपलब्ध जानकारी बताता हूँ और आधिकारिक पात्रता निर्णय नहीं करता।",
            "sources": [],
            "grounded": True
        }
    if normalized in {
        "help",
        "what can you do",
        "what can you help with",
        "how can you help me",
        "help me",
        "your capabilities"
    }:
        return {
            "answer": "I can help you:\n- Find services listed in JanSahayak\n- Understand listed eligibility, fees and estimated processing time\n- Find required documents listed for a service\n- Understand application steps\n- Check the recorded status or officer-requested corrections for an application you own (select it above)\n\nI only report information available in the portal and don't make official eligibility decisions.",
            "sources": [],
            "grounded": True
        }
    # Service discovery/listing intent, even when a short query contains no service name.
    if normalized in {
        "list services",
        "available services",
        "services list",
        "list all services",
        "what services are available",
        "which services are available",
        "show services",
        "list available services",
        "available service list"
    }:
        if not service_records:
            return {
                "answer": "There are currently no active services configured in the catalogue. Please contact the portal administrator to configure services.",
                "sources": [],
                "grounded": True
            }
        listing = "\n".join(f"- **{s.get('name', 'Service')}**" + (f" — {s.get('short_description')}" if s.get('short_description') else "") for s in service_records[:30])
        return {
            "answer": "These services are currently listed in JanSahayak:\n"+listing,
            "sources": [{
                "id": s.get("id"),
                "title": s.get("name", "Government service"),
                "type": "service"
            } for s in service_records[:30]],
            "grounded": True
        }
    if application_record and any(k in normalized for k in (
        "status",
        "track",
        "progress",
        "missing",
        "correction",
        "documents",
        "remark",
        "request",
        "pending"
    )):
        app = application_record
        sources = [{
            "id": "application",
            "title": f"Application {app.get('referenceNumber', '')}",
            "type": "application"
        }]
        missing = app.get("requestedDocuments") or []
        docs = app.get("documents") or []
        if any(k in normalized for k in ("missing", "correction", "document", "remark", "request")):
            details = []
            if missing:
                details.append("Officer-requested items: " + ", ".join(map(str, missing)))
            absent = [d.get("title") or d.get("documentType") for d in docs if str(d.get("status", "" )).lower() in ("missing", "rejected", "action_required")]
            if absent:
                details.append("Document items marked for attention: " + ", ".join(absent))
            if app.get("officerRemarks"):
                details.append("Officer remarks: " + str(app["officerRemarks"]))
            answer = "\n".join(details) if details else "No outstanding document request or correction details are recorded in the application data currently available. Check the application page for the latest updates."
        else:
            answer = f"Application {app.get('referenceNumber', '')} is currently recorded as **{app.get('status', 'unknown').replace('_', ' ')}** for {app.get('serviceName', 'the service')}. Last updated: {app.get('updatedAt', 'not recorded')}. This is the portal's recorded status, not a decision prediction."
        return {"answer": answer, "sources": sources, "grounded": True}
    matched = rank_services(q, service_records)
    if not matched:
        if language == "hi":
            return {
                "answer": "मुझे जनसहायक की वर्तमान सेवा सूची में इस प्रश्न के लिए समर्थित जानकारी नहीं मिली, इसलिए मैं अनुमान नहीं लगाऊँगा। किसी विशिष्ट सेवा का नाम और दस्तावेज़ पूछें, या ‘उपलब्ध सेवाएँ सूचीबद्ध करें’ पूछें। यदि सेवा सूची में होनी चाहिए, तो व्यवस्थापक को सूची कॉन्फ़िगर करने की आवश्यकता हो सकती है।",
                "sources": [],
                "grounded": True
            }
        examples = "Try asking about a specific service name, such as ‘Income Certificate documents’, or ask ‘List available services’."
        return {
            "answer": "I couldn't find supporting information in the currently configured service catalogue, so I won't guess. "+examples+" If the service is expected to be listed, the catalogue may need to be configured by an administrator.",
            "sources": [],
            "grounded": True
        }
    parts = []
    sources = []
    for s in matched:
        sid = s.get("id")
        sources.append({"id": sid, "title": s.get("name", "Government service"), "type": "service"})
        if s.get("short_description"):
            parts.append(f"**{s.get('name')}**: {s.get('short_description')}")
        if s.get("full_description"):
            parts.append(str(s.get("full_description")))
        if s.get("eligibility_summary"):
            es = s.get("eligibility_summary")
            parts.append("Eligibility information listed: " + ("; ".join(map(str, es)) if isinstance(es, list) else str(es)))
        req = s.get("requirements") or []
        if req:
            parts.append("Documents listed for this service: " + "; ".join(f"{r.get('title', 'Document')} ({'mandatory' if r.get('mandatory') else 'optional'})" + (f" — {r.get('description')}" if r.get('description') else "") for r in req))
        if s.get("processing_days") is not None:
            parts.append(f"Listed processing time: {s['processing_days']} days (catalogue estimate).")
        if s.get("fee_inr") is not None:
            parts.append(f"Listed fee: ₹{s['fee_inr']}.")
    answer = ("\n\n".join(parts)+"\n\nये विवरण जनसहायक की सेवा सूची से लिए गए हैं। सहायक आधिकारिक पात्रता निर्णय नहीं करता।" if language == "hi" else "\n\n".join(parts)+"\n\nThese details are retrieved from JanSahayak's configured service catalogue. The assistant does not make an official eligibility decision.")
    return {"answer": answer, "sources": sources, "grounded": True}
