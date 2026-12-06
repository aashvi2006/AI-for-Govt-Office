export interface ScanReport {
    classification?: { predicted?: string | null; evidence?: string[]; status?: string; matched_categories?: string[]; matched_rules?: Record<string, string[]>; missing_rule_fields?: Record<string, string[]>; supported_types?: string[] };
    ocr_status?: string;
    ocr_text?: string;
    ocr_pages?: Array<{ page: number; text?: string }>;
    extraction_status?: string;
    field_details?: Record<string, { value?: unknown; evidence?: string | null; evidence_valid?: boolean; pages?: number[] }>;
    feedback?: Array<{ field: string; status: string; message: string }>;
    notes?: string;
}
const categoryNames: Record<string, string> = { identity: 'Identity proof', income: 'Income proof', education: 'Academic marksheet', residence: 'Address proof' };
const categoryName = (value: string) => categoryNames[value] || value.replaceAll('_', ' ');
export function DocumentScanReport({ report }: { report: ScanReport }) {
    return <div className="small mt-3">
        <div><strong>Detected type:</strong> {report.classification?.predicted ? categoryName(report.classification.predicted) : 'Not classified'}</div>
        {!!report.classification?.matched_categories?.length && <div><strong>Matching proof categories:</strong> {report.classification.matched_categories.map(categoryName).join(', ')}</div>}
        {report.classification?.missing_rule_fields && <details className="mt-1"><summary>Classification rule details</summary>{Object.entries(report.classification.missing_rule_fields).map(([kind, missing]) => <div key={kind}><strong>{categoryName(kind)}:</strong> {missing.length ? `Missing: ${missing.map(f => f.replaceAll('_', ' ')).join(', ')}` : 'Required fields present'}</div>)}</details>}
        <div><strong>Text extraction:</strong> {report.ocr_status || 'Not available'} · <strong>AI extraction:</strong> {report.extraction_status || 'Not available'}</div>
        {report.classification?.evidence?.length ? <p>Classification evidence: {report.classification.evidence.join(', ')}</p> : null}
        {report.notes && <p>{report.notes}</p>}
        <div className="table-responsive"><table className="table table-sm"><thead><tr><th>Field</th><th>Value</th><th>Source evidence</th></tr></thead><tbody>
            {Object.entries(report.field_details || {}).filter(([, v]) => v.evidence_valid && v.value != null).map(([k, v]) => <tr key={k}><td>{k.replaceAll('_', ' ')}</td><td>{String(v.value)}</td><td>{v.evidence}{v.pages?.length ? ` (page ${v.pages.join(', ')})` : ''}</td></tr>)}
        </tbody></table></div>
        <h3 className="h6">Document feedback</h3>
        {(report.feedback || []).map((f, i) => <div key={i} className="border-bottom py-1"><strong>{f.field.replaceAll('_', ' ')}: </strong><span className={f.status === 'passed' ? 'text-success' : ['not_checked', 'info'].includes(f.status) ? 'text-secondary' : 'text-warning'}>{f.status.replaceAll('_', ' ')}</span> — {f.message}</div>)}
        <details className="mt-2"><summary>Read extracted text</summary>{report.ocr_pages?.length ? report.ocr_pages.map(p => <div key={p.page}><strong>Page {p.page}</strong><pre className="text-wrap" style={{overflowWrap: 'anywhere'}}>{p.text || 'No readable text'}</pre></div>) : <pre className="text-wrap">{report.ocr_text || 'No readable text'}</pre>}</details>
        <p className="text-secondary mt-2">AI checks text and field formats only. Authenticity and final eligibility require authorized review.</p>
    </div>;
}

// Adapt application verification reports to the same vault presentation.
import type { VerificationDocumentReport } from '../types/application';
export function ApplicationDocumentScan({ report }: { report: VerificationDocumentReport }) {
    return <DocumentScanReport report={{ classification: report.classification, ocr_status: report.ocrStatus, extraction_status: report.extractionStatus, ocr_text: report.ocrText, ocr_pages: report.ocrPages?.map((p, i) => ({page: p.page ?? i + 1, text: p.text})), field_details: Object.fromEntries(Object.entries(report.fieldDetails || {}).map(([field, detail]) => [field, { ...detail, value: detail.value ?? report.fields?.[field] }])), feedback: report.feedback, notes: report.notes }} />;
}
