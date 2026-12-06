import { getErrorMessage } from '../../utils/errorMessages';
import { useEffect, useState } from 'react';
import { apiClient } from '../../services/api';
type Finding = {
    findingId?: string;
    id?: string;
    title?: string;
    description?: string;
    severity?: string;
    status?: string;
    evidence?: unknown;
    fieldAffected?: string;
    officerReview?: {
        action: string;
        remarks: string;
        reviewerId?: string;
    };
};
type Report = {
    findings?: Finding[];
    documents?: Array<Record<string, unknown>>;
    humanReview?: Record<string, unknown>;
    summary?: string;
    consistencyScore?: number;
    overallScore?: number | null;
};
type QueueItem = {
    applicationId: string;
    verificationRunId?: string;
    referenceNumber?: string;
    findingCount?: number;
    humanReview?: Record<string, unknown>;
};
export function OfficerEvidenceReview({ applicationId }: {
    applicationId: string;
}) {
    const [report, setReport] = useState<Report | null>(null);
    const [runId, setRunId] = useState('');
    const [actions, setActions] = useState<Record<string, string>>({});
    const [remarks, setRemarks] = useState<Record<string, string>>({});
    const [reviewNote, setReviewNote] = useState('');
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');
    useEffect(() => {
        let alive = true;
        (async () => {
            try {
                const { data: queue } = await apiClient.get<QueueItem[]>('/officer/review-queue');
                const item = queue.find((q) => q.applicationId === applicationId);
                if (!item?.verificationRunId)
                    throw new Error('No verification report found. Run verification first.');
                const { data } = await apiClient.get<Report>(`/verification/verification/${item.verificationRunId}`);
                if (alive) {
                    setRunId(item.verificationRunId);
                    setReport(data);
                }
            }
            catch (e) {
                if (alive)
                    setError(getErrorMessage(e, 'Unable to load evidence review.'));
            }
            finally {
                if (alive)
                    setLoading(false);
            }
        })();
        return () => {
            alive = false;
        };
    }, [applicationId]);
    const submit = async () => {
        if (!report || !runId)
            return;
        const updates = (report.findings || []).filter((f) => f.findingId || f.id).map((f) => ({
            findingId: String(f.findingId || f.id), action: actions[String(f.findingId || f.id)] || f.officerReview?.action,
            remarks: remarks[String(f.findingId || f.id)] ?? f.officerReview?.remarks ?? '',
        })).filter((u) => u.action);
        setSaving(true);
        setError('');
        setMessage('');
        try {
            const { data } = await apiClient.post(`/officer/applications/${applicationId}/review`, { updates, reviewNote });
            setReport((prev) => prev ? { ...prev, findings: data.findings, humanReview: data.humanReview } : prev);
            setMessage('Officer review saved successfully.');
        }
        catch (e: any) {
            setError(getErrorMessage(e, 'Review save failed.'));
        }
        finally {
            setSaving(false);
        }
    };
    if (loading)
        return <div className="js-card p-4 mt-4">Loading evidence and findings…</div>;
    return <section className="js-card p-4 mt-4">
        <h2 className="h5 fw-bold mb-3"><i className="bi bi-clipboard2-check me-2"/>Phase 6 · Evidence & Finding Review</h2>
        {error && <div className="alert alert-warning small">{error}</div>}
        {message && <div className="alert alert-success small">{message}</div>}
        {!report ? <p className="text-muted mb-0">Run verification to generate findings and evidence for review.</p> : <>
            <div className="row g-3 mb-3">
                <div className="col-sm-4">
                    <div className="border rounded p-3">
                        <small className="text-muted">Automated assessment</small>
                        <div className="fs-4 fw-bold">Officer review</div>
                    </div>
                </div>
                <div className="col-sm-4">
                    <div className="border rounded p-3">
                        <small className="text-muted">Consistency score</small>
                        <div className="fs-4 fw-bold">{report.consistencyScore ?? '—'}</div>
                    </div>
                </div>
                <div className="col-sm-4">
                    <div className="border rounded p-3">
                        <small className="text-muted">Findings</small>
                        <div className="fs-4 fw-bold">{report.findings?.length ?? 0}</div>
                    </div>
                </div>
            </div>
            <p className="small text-muted">{report.summary}</p>
            {(report.findings || []).map((f, index) => {
                const fid = String(f.findingId || f.id || `unreviewable-${index}`);
                const hasId = Boolean(f.findingId || f.id);
                return <div key={fid} className="border rounded p-3 mb-3">
                <div className="d-flex justify-content-between gap-2">
                    <h3 className="h6 fw-semibold mb-1">{f.title || 'Verification finding'}</h3>
                    <span className="badge text-bg-light">{f.severity || 'info'}</span>
                </div>
                <p className="small mb-2">{f.description || 'No description provided.'}</p>
                {f.fieldAffected && <div className="small text-muted mb-2">Field: {f.fieldAffected}</div>}
                {f.evidence !== undefined && <details className="mb-2">
                    <summary className="small">Evidence</summary>
                    <pre className="small bg-light p-2 rounded mt-2 text-wrap">
                        {typeof f.evidence === 'string' ? f.evidence : JSON.stringify(f.evidence, null, 2)}
                    </pre>
                </details>}
                {f.officerReview && <div className="alert alert-info py-2 small">Previously reviewed: <strong>{f.officerReview.action}</strong> — {f.officerReview.remarks}</div>}
                {hasId ? <>
                    <label className="form-label small fw-semibold">Disposition</label>
                    <select
                        className="form-select form-select-sm mb-2"
                        value={actions[fid] || f.officerReview?.action || ''}
                        onChange={(e) => setActions((p) => ({ ...p, [fid]: e.target.value }))}
                    >
                        <option value="">Leave unchanged</option>
                        <option value="confirmed">Confirmed</option>
                        <option value="dismissed">Dismissed</option>
                        <option value="needs_follow_up">Needs follow-up</option>
                    </select>
                    <label className="form-label small fw-semibold">Remarks</label>
                    <textarea
                        className="form-control form-control-sm"
                        rows={2}
                        value={remarks[fid] ?? f.officerReview?.remarks ?? ''}
                        onChange={(e) => setRemarks((p) => ({ ...p, [fid]: e.target.value }))}
                        placeholder="Explain your review…"
                    />
                </> : <div className="alert alert-secondary small mb-0">This finding has no review ID and cannot be individually updated.</div>}
            </div>;
            })}
            <label className="form-label fw-semibold">Overall review note</label>
            <textarea
                className="form-control mb-3"
                rows={3}
                value={reviewNote}
                onChange={(e) => setReviewNote(e.target.value)}
                placeholder="Summary of the officer's review…"
            />
            <button
                className="btn btn-gov-primary"
                onClick={submit}
                disabled={saving}
            >
                {saving ? 'Saving…' : 'Save finding review'}
            </button>
        </>}
    </section>;
}
