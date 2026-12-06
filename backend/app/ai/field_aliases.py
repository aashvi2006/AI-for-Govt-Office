"""Conservative, literal OCR label recovery shared by both document workflows."""
import re
from datetime import date
from decimal import Decimal
from app.ai.deterministic_verification import normalize

LABELS = {
    'full_name': r'(?:full name|name of (?:the )?(?:applicant|student|candidate|citizen|holder|beneficiary|person)|(?:applicant|student|candidate|citizen|holder|beneficiary|person)\s*(?:full\s*)?name|name)',
    'date_of_birth': r'(?:date\s*of\s*birth|d\s*\.?\s*o\s*\.?\s*b\.?|birth date|birthdate)',
    'gender': r'(?:gender|sex)',
    'income_amount': r'(?:(?:total\s+)?(?:annual\s+)?(?:family\s+|household\s+)?income(?:\s+(?:amount|per annum|from all sources))?)',
    'monthly_income': r'(?:(?:total[ \t]+)?monthly[ \t]+(?:family[ \t]+|household[ \t]+)?income|income per month|monthly salary)',
    'institution': r'(?:name of (?:the )?(?:school|college|university|institution|institute|educational institution)|(?:school|college|university|institution|institute|educational institution)(?:\s+name)?)',
    'address': r'(?:(?:residential|permanent|current|postal|home|correspondence|mailing|present|residence)\s+address|address)',
}
# Recognize adjacent labels when OCR places multiple fields on one line. Include
# unrelated labels as boundaries, without extracting them as the citizen's name.
_BOUNDARY = '|'.join(LABELS.values()) + r'|(?:father|mother|parent|guardian|spouse)(?:[’\']?s)?\s+name|name of (?:the )?(?:father|mother|parent|guardian|spouse)|issue date|date of issue|expiry date|valid until|roll (?:no\.?|number)|certificate (?:no\.?|number)|id (?:no\.?|number)|monthly income|phone|mobile|email'
_EXPLICIT = re.compile(r'(?<!\w)(?:' + _BOUNDARY + r')[ \t]*[:=–][ \t]*', re.I)
_GENDER = {'male':'male','m':'male','पुरुष':'male','female':'female','f':'female','महिला':'female','other':'other','transgender':'transgender','non-binary':'non-binary','nonbinary':'non-binary','third gender':'third gender'}
_MISSING = {'name','unknown','n/a','na','none','null','not available','not applicable','address','school','college','university','institution','institute','school name','college name','institution name','full name','-'}


def valid_value(field, value):
    if value is None or not str(value).strip():
        return False
    value = str(value).strip()
    if field == 'date_of_birth':
        normalized = normalize(value, field)
        return bool(normalized and normalized <= date.today().isoformat())
    if field in ('income_amount', 'monthly_income'):
        normalized = normalize(value, field)
        return normalized is not None and Decimal(normalized) >= 0
    if field == 'gender':
        return value.casefold() in _GENDER
    if field in ('full_name','institution','address'):
        return any(c.isalpha() for c in value) and value.casefold() not in _MISSING
    return True


def normalized_key(field, value):
    if field in ('date_of_birth','income_amount','monthly_income'):
        return normalize(value, field)
    if field == 'gender':
        return _GENDER.get(str(value).strip().casefold())
    if field in ('full_name','institution','address'):
        return ' '.join(str(value).casefold().split())
    return value


def candidates(text, field):
    pattern = LABELS.get(field)
    if not pattern:
        return {}
    # Explicit label may be on the same line or immediately above the value.
    start = re.compile(r'^[ \t]*'+pattern+r'[ \t]*(?:[:=–-][ \t]*|[ \t]+)([^\r\n]+?)[ \t]*$', re.I)
    found = {}
    def add(value, evidence):
        value = value.strip()
        if field == 'full_name' and (re.match(r'of\b', value, re.I) or ':' in value or any(c.isdigit() for c in value)):
            return
        if field == 'institution' and re.search(r'^(?:leaving certificate|certificate|name|id card|identity card|report card|mark\s*sheet|of birth)\b', value, re.I):
            return
        if field in ('income_amount', 'monthly_income'):
            value = re.sub(r'\s*(?:only|per annum|per month)\s*$', '', value, flags=re.I) if field == 'monthly_income' else re.sub(r'\s*(?:only|per annum)\s*$', '', value, flags=re.I)
        if not valid_value(field, value):
            return
        key = normalized_key(field, value)
        found[key] = (key if field in ('date_of_birth','income_amount','monthly_income','gender') else value, evidence.strip())
    lines = (text or '').splitlines(keepends=True)
    for index, original in enumerate(lines):
        line = original.rstrip('\r\n')
        markers = list(_EXPLICIT.finditer(line))
        # Preserve verbatim substrings; never manufacture source quotations.
        segments = []
        if markers:
            if markers[0].start() > 0:
                segments.append(line[:markers[0].start()])
            for i, marker in enumerate(markers):
                end = markers[i+1].start() if i+1 < len(markers) else len(line)
                segments.append(line[marker.start():end])
        else:
            segments = [line]
        for segment in segments:
            m = start.fullmatch(segment)
            if field == 'institution' and not markers and re.match(r'^[ \t]*(?:university|college|school|institute) of\b', segment, re.I):
                add(segment, segment)
            elif m:
                add(m.group(1), segment)
        # "DOB:\n01/01/2000" and similar stacked OCR layouts.
        if re.fullmatch(r'[ \t]*'+pattern+r'[ \t]*[:=–-]?[ \t]*', line, re.I) and index+1 < len(lines):
            next_line = lines[index+1].strip()
            if next_line and not _EXPLICIT.search(next_line):
                add(next_line, original+lines[index+1].rstrip('\r\n'))
        # A standalone gender label on ID cards is a literal value, not an
        # inference from the citizen's name or photograph.
        if field == 'gender' and line.strip().casefold() in _GENDER:
            add(line, line)
        # Common institutional headings, with a distinctive name, not a generic
        # title such as SCHOOL LEAVING CERTIFICATE or SCHOOL NAME.
        if field == 'institution' and not markers and not start.fullmatch(line):
            heading = line.strip()
            if re.search(r'\b(?:school|college|university|institute)\b', heading, re.I) and len(heading.split()) >= 2 and not re.search(r'certificate|mark\s*sheet|report card|statement|(?:school|college|university|institute)\s+name|examination|address|recognised|affiliated|name of|^board of', heading, re.I) and not re.search(r'[:=\d]', heading):
                add(heading, line)
    return found


def merge_labelled_fields(result, text):
    values = result.setdefault('fields', {})
    details = result.setdefault('field_details', {})
    def invalidate(field):
        values[field] = None
        details[field] = {'value': None, 'evidence': None, 'evidence_valid': False, 'confidence': None}
    for field in LABELS:
        found = candidates(text, field)
        if len(found) > 1:
            invalidate(field)
            continue
        if not found:
            continue
        key, (value, evidence) = next(iter(found.items()))
        prior = details.get(field, {})
        if prior.get('evidence_valid') and prior.get('value') is not None:
            if normalized_key(field, prior['value']) != key:
                invalidate(field)
                continue
        values[field] = value
        details[field] = {'value': value, 'evidence': evidence, 'evidence_valid': True, 'confidence': None, 'source': 'labelled_ocr'}
    return result


def evidence_label_compatible(field, evidence):
    """Reject an explicitly unrelated label, while allowing unlabelled facts."""
    if not evidence:
        return False
    source = str(evidence).strip()
    if field == 'full_name':
        parent = r"^(?:father|mother|parent|guardian|spouse)(?:[’']?s)?\s+name\b|^name of (?:the )?(?:father|mother|parent|guardian|spouse)\b"
        if re.search(parent, source, re.I):
            return False
    if field == 'date_of_birth' and re.match(r'^(?:issue date|date of issue|expiry date|valid (?:from|until)|issued on)\b', source, re.I):
        return False
    if field == 'income_amount' and re.search(r'\b(?:monthly income|income per month|monthly salary|per month|p\.?m\.?)\b', source, re.I):
        return False
    return True
