import { getErrorMessage } from '../../utils/errorMessages';
import { useState } from 'react';
import { apiClient } from '../../services/api';
import type { UploadedDocument } from '../../types/document';
type Indicator = {
    code: string;
    status: string;
    title: string;
    message: string;
    evidence?: unknown;
};
type Result = {
    indicators: Indicator[];
    summary: string;
    trustedIssuerVerification: string;
    trustedIssuerReason: string;
};
export function Phase9DocumentIndicators({ documents }: {
    documents: UploadedDocument[];
}) {
    const [results, setResults] = useState<Record<string, Result>>({});
    const [loading, setLoading] = useState<string | null>(null);
    const [errors, setErrors] = useState<Record<string, string>>({});
    const load = async (doc: UploadedDocument) => {
        setLoading(doc.id);
        setErrors((old) => ({ ...old, [doc.id]: '' }));
        try {
            const response = await apiClient.get(`/documents/${encodeURIComponent(doc.id)}/indicators`);
            setResults((old) => ({ ...old, [doc.id]: response.data }));
        }
        catch (e) {
            setErrors((old) => ({ ...old, [doc.id]: getErrorMessage(e, 'Indicator analysis failed or unavailable.') }));
        }
        finally {
            setLoading(null);
        }
    };
    if (!documents.length)
        return null;
    return <section className="js-card p-4 mb-4">
        <h2 className="h5 fw-bold mb-2"><i className="bi bi-shield-check text-primary me-2"/>Phase 9 · Advanced Document Indicators</h2>
        <p className="small text-muted">Preliminary checks only. These indicators do not establish authenticity, fraud, eligibility, or a final decision.</p>
        {documents.map(doc => <div className="border rounded-3 p-3 mb-3" key={doc.id}>
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
                <strong>{doc.title || doc.documentType}</strong>
                <button
                    className="btn btn-sm btn-gov-outline"
                    disabled={loading === doc.id}
                    onClick={() => load(doc)}
                >
                    {loading === doc.id ? 'Checking…' : 'Run indicators'}
                </button>
            </div>
            {errors[doc.id] && <div className="alert alert-warning small mt-2 mb-0">{errors[doc.id]}</div>}
            {results[doc.id] && <div className="mt-3">
                <div className="small text-muted mb-2">{results[doc.id].summary}</div>
                <div className="list-group list-group-flush">
                    {results[doc.id].indicators.map((ind, i) => <div
                        className="list-group-item px-0"
                        key={`${ind.code}-${i}`}
                    >
                        <div className="d-flex align-items-start gap-2">
                            <span className={`badge ${ind.status === 'PASS' ? 'bg-success' : ind.status === 'WARNING' ? 'bg-warning text-dark' : ind.status === 'INFO' ? 'bg-info text-dark' : 'bg-secondary'}`}>
                                {ind.status}
                            </span>
                            <div>
                                <div className="fw-semibold small">{ind.title}</div>
                                <div className="small">{ind.message}</div>
                                {ind.evidence !== undefined && <pre className="small text-muted mt-1 mb-0 text-wrap">
                                    {typeof ind.evidence === 'string' ? ind.evidence : JSON.stringify(ind.evidence, null, 2)}
                                </pre>}
                            </div>
                        </div>
                    </div>)}
                </div>
                <div className="small mt-2 text-muted">Trusted issuer verification: {results[doc.id].trustedIssuerVerification} — {results[doc.id].trustedIssuerReason}</div>
            </div>}
        </div>)}
    </section>;
}
