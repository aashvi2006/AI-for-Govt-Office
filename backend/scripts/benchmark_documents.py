"""Generate fictional input files and measure actual OCR/classification (not Gemini)."""
import json, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from app.ai.ocr_v2 import process_document
from app.ai.classification import classify
from app.ai.document_validator import validate_document, DocumentValidationError

ROOT=Path(__file__).resolve().parents[2]/'data'/'phase13'/'actual_documents'

def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    font=ImageFont.truetype('DejaVuSans.ttf',34)
    categories=[
        ('clean',8),
        ('missing_fields',4),
        ('poor_quality',4),
        ('ocr_challenges',4),
        ('cross_document',5),
        ('invalid',3)
    ]
    cases=[]
    for cat,count in categories:
        for i in range(count):
            n=len(cases)+1
            name=f'Sample Person {n:02d}'
            if cat=='invalid':
                path=ROOT/f'{n:02d}.png'
                path.write_bytes(b'not a valid image')
                start=time.perf_counter()
                try:
                    validate_document(path.read_bytes(),path.name,'image/png')
                    rejected=False
                except DocumentValidationError:
                    rejected=True
                cases.append({
                    'file':path.name,
                    'category':cat,
                    'expected_rejection':True,
                    'rejected':rejected,
                    'latency_ms':round((time.perf_counter()-start)*1000,2)
                })
                continue
            im=Image.new('RGB',(1100,780),'white')
            draw=ImageDraw.Draw(im)
            lines=['SYNTHETIC TEST DOCUMENT - NOT VALID','INCOME CERTIFICATE',f'Name: {name}']
            if cat!='missing_fields':
                lines.append('Annual Income: 250000')
            lines+=[
                'Issuer: Fictional Testing Office',
                'Certificate number: TEST-ONLY-'+str(n),
                'Issue date: 01/01/2025'
            ]
            for j,line in enumerate(lines):
                draw.text((40,50+j*75),line,font=font,fill='black')
            if cat=='poor_quality':
                im=im.filter(ImageFilter.GaussianBlur(3+i))
            if cat=='ocr_challenges':
                im=im.rotate(3+i*2,fillcolor='white')
            path=ROOT/f'{n:02d}.png'
            im.save(path)
            start=time.perf_counter()
            result=process_document(path,'image/png')
            prediction=classify(result['text'],'income')
            text=result['text'].casefold()
            cases.append({
                'file':path.name,
                'category':cat,
                'ground_truth':{
                    'name':name,
                    'income':None if cat=='missing_fields' else '250000',
                    'document_type':'income',
                    'application_name':'Different Fictional Person' if cat=='cross_document' else name
                },
                'ocr_status':result['status'],
                'name_present':name.casefold() in text,
                'income_present':'250000' in text,
                'predicted_type':prediction['predicted'],
                'latency_ms':round((time.perf_counter()-start)*1000,2)
            })
    valid=[c for c in cases if c['category']!='invalid']
    invalid=[c for c in cases if c['category']=='invalid']
    report={
        'dataset_size':len(cases),
        'valid_documents':len(valid),
        'ocr_completed':sum(c['ocr_status']=='completed' for c in valid),
        'classification_correct':sum(c['predicted_type']=='income' for c in valid),
        'exact_name_present':sum(c['name_present'] for c in valid),
        'invalid_rejected':sum(c['rejected'] for c in invalid),
        'mean_ocr_and_classification_ms':round(sum(c['latency_ms'] for c in valid)/len(valid),2),
        'scope':'Actual local OCR and heuristic classification only; no Gemini, end-to-end verification or cross-document precision/recall measured. All valid samples use income certificate layout.',
        'cases':cases
    }
    (ROOT.parent/'actual_ocr_benchmark.json').write_text(
        json.dumps(report,indent=2),
        encoding='utf-8'
    )
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
if __name__=='__main__':
    main()
