import { getErrorMessage } from '../../utils/errorMessages';
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ApplicationDocumentScan } from '../../components/DocumentScanReport';
import { LoadingSpinner } from '../../components/LoadingSpinner';
import { StatusBadge } from '../../components/StatusBadge';
import { applicationService } from '../../services/applicationService';
import type { Application } from '../../types/application';
import { formatDateTime } from '../../utils/helpers';
export function VerificationResults() {
    const { applicationId } = useParams<{
        applicationId: string;
    }>();
    const [application, setApplication] = useState<Application | null>(null);
    const [loading, setLoading] = useState(true);
    const [running, setRunning] = useState(false);
    const [corrections, setCorrections] = useState<Record<string, string>>({});
    const [error, setError] = useState<string | null>(null);
    useEffect(() => {
        if (!applicationId)
            return;
        let active = true;
        applicationService
            .getApplicationById(applicationId)
            .then((app) => {
            if (active)
                setApplication(app);
        })
            .catch((err) => {
            if (active)
                setError(getErrorMessage(err, 'Unable to load results.'));
        })
            .finally(() => {
            if (active)
                setLoading(false);
        });
        return () => {
            active = false;
        };
    }, [applicationId]);
    const processing = application?.status === 'ai_verifying';
    useEffect(() => {
        if (!applicationId || !processing || running) return;
        let active = true;
        let fetching = false;
        const timer = window.setInterval(async () => {
            if (fetching) return;
            fetching = true;
            try { const result = await applicationService.getApplicationById(applicationId); if (active) setApplication(result); }
            catch (err) { if (active) setError(getErrorMessage(err, 'Unable to refresh verification.')); }
            finally { fetching = false; }
        }, 3000);
        return () => { active = false; window.clearInterval(timer); };
    }, [applicationId, processing, running]);
    const handleRerun = async () => {
        if (!application)
            return;
        setRunning(true);
        setError(null);
        try {
            const res = await applicationService.runAiVerification(application.id);
            setApplication(res.application);
            setCorrections({});
        }
        catch (err) {
            setError(getErrorMessage(err, 'Failed to run verification.'));
        }
        finally {
            setRunning(false);
        }
    };
    const confirmSubmission = async () => {
        if (!application?.aiReport?.verificationRunId)
            return;
        setRunning(true);
        setError(null);
        try {
            const res = await applicationService.runAiVerification(application.id, { runId: application.aiReport.verificationRunId, corrections });
            setApplication(res.application);
            setCorrections({});
        }
        catch (err) {
            setError(getErrorMessage(err, 'Unable to confirm submission'));
        }
        finally {
            setRunning(false);
        }
    };
    if (loading)
        return <LoadingSpinner message="Loading AI verification results..."/>;
    if (!application) {
        return <div className="alert alert-danger">{error || 'Application not found.'}</div>;
    }
    const report = application.aiReport;
    const passed = report?.findings.filter(f => f.checkStatus === 'passed' || f.status === 'PASS' || f.type === 'passed') ?? [];
    const outstanding = report?.findings.filter(f => !passed.includes(f)) ?? [];
    return (<div style={{ maxWidth: 980 }} className="mx-auto">
        <div className="d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-2 mb-3">
            <Link
                to={`/citizen/applications/${application.id}/track`}
                className="text-decoration-none small fw-medium"
            >
          <i className="bi bi-arrow-left me-1"/>
          Go to Application Tracker
        </Link>
            <span className="font-mono-code small text-muted">
          Ref: {application.referenceNumber}
        </span>
        </div>
        <div className="js-card p-4 mb-4">
            <div className="d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-3">
                <div>
                    <div className="d-flex align-items-center gap-2 mb-1">
                        <h1 className="h4 fw-bold mb-0">AI Pre-Verification Results</h1>
                        <StatusBadge status={application.status}/>
                    </div>
                    <div className="small text-muted">
              {application.serviceName} · {application.department}
            </div>
                </div>
                <div className="d-flex gap-2">
                    <Link
                        to={`/citizen/applications/${application.id}/documents`}
                        className="btn btn-outline-secondary btn-sm"
                    >
              <i className="bi bi-upload me-1"/>
              Update Documents
            </Link>
                    <button
                        type="button"
                        onClick={() => void handleRerun()}
                        disabled={running || ["under_officer_review", "approved", "rejected"].includes(application.status)}
                        className="btn btn-gov-primary btn-sm"
                    >
                        {running ? (<LoadingSpinner compact message="Re-verifying..."/>) : (<>
                  <i className="bi bi-arrow-clockwise me-1"/>
                  Re-run AI Check
                </>)}
                    </button>
                </div>
            </div>
        </div>
        {error && <div role="alert" className="alert alert-danger">{error}</div>}
        {processing && <div role="status" className="alert alert-info">Verification is in progress. Results refresh automatically.</div>}
        {report?.processingStatus === 'processing_failed' && <div role="alert" className="alert alert-warning">Some automated checks could not complete. Manual review is required.</div>}
        {report?.submissionPending && ['documents_pending', 'action_required'].includes(application.status) && (<section className="js-card p-4 mb-4">
            <h2 className="h5">Review your information before submission</h2>
            <p>Suggestions are advisory. Accept, edit or leave each suggestion unused. Existing information is preserved unless you explicitly change it.</p>
            {(report.suggestions || []).map(s => <div key={s.field} className="mb-3">
                <label className="form-label" htmlFor={`suggest-${s.field}`}>{s.label} — current: {String(application.formData[s.field] ?? 'Not entered')}</label>
                <div className="input-group">
                    <input
                        id={`suggest-${s.field}`}
                        className="form-control"
                        value={corrections[s.field] ?? String(application.formData[s.field] ?? '')}
                        onChange={e => setCorrections(old => ({ ...old, [s.field]: e.target.value }))}
                    />
                    <button
                        type="button"
                        className="btn btn-outline-primary"
                        onClick={() => setCorrections(old => ({ ...old, [s.field]: s.value }))}
                    >Use suggestion: {s.value}</button>
                    <button
                        type="button"
                        className="btn btn-outline-secondary"
                        onClick={() => setCorrections(old => {
                            const next = { ...old };
                            delete next[s.field];
                            return next;
                        })}
                    >Keep original</button>
                </div>
            </div>)}
            <button
                className="btn btn-gov-primary"
                disabled={running || processing || report.missingDocuments.length > 0}
                onClick={() => void confirmSubmission()}
            >Confirm information and submit for officer review</button>
        </section>)}
        {!report ? (<div className="js-card p-5 text-center">
            <i className="bi bi-cpu fs-1 text-primary d-block mb-2"/>
            <h5 className="fw-bold">AI Verification Not Yet Run</h5>
            <p className="text-muted small mb-3">
            Upload your mandatory documents and run the AI pre-check to see missing items or discrepancies.
          </p>
            <button
                type="button"
                className="btn btn-gov-primary"
                onClick={() => void handleRerun()}
                disabled={running || processing}
            >
            Run AI Verification Now
          </button>
        </div>) : (<>
            <div className="row g-3 mb-4">
                <div className="col-md-4">
                    <div className="js-card p-3 h-100 d-flex align-items-center gap-3">
                        <div>
                            <div className="small text-muted">Automated checks</div>
                            <div className="fw-bold text-dark">{passed.length} passed · {outstanding.length} require review</div>
                            <div className="small text-muted">
                                {report.processingStatus === 'processing_failed' ? 'Processing incomplete' : 'Officer decision required'}
                            </div>
                            <div className="small text-muted">
                    Checked {formatDateTime(report.generatedAt)}
                  </div>
                        </div>
                    </div>
                </div>
                <div className="col-md-4">
                    <div className="js-card p-3 h-100">
                        <div className="small text-muted mb-1">Document Completeness</div>
                        <div className="fs-4 fw-bold mb-1">{report.completenessScore}%</div>
                        <div className="progress" style={{ height: 6 }}>
                            <div
                                className={`progress-bar ${report.completenessScore === 100 ? 'bg-success' : 'bg-warning'}`}
                                style={{ width: `${report.completenessScore}%` }}
                            />
                        </div>
                        <div className="small text-muted mt-2">
                            {report.missingDocuments.length === 0
                ? 'All mandatory documents attached'
                : `${report.missingDocuments.length} mandatory document(s) missing`}
                        </div>
                    </div>
                </div>
                <div className="col-md-4">
                    <div className="js-card p-3 h-100">
                        <div className="small text-muted mb-1">Compared Field Consistency</div>
                        <div className="fs-4 fw-bold mb-1">
                            {report.consistencyScore === null ? "Not checked" : `${report.consistencyScore}%`}
                        </div>
                        <div className="small">
                  Official decision: <span className="badge bg-secondary-subtle text-secondary">Officer review required</span>
                </div>
                    </div>
                </div>
            </div>
            <div className="js-card p-4 mb-4">
                <h2 className="h6 fw-bold mb-2">AI Assessment Summary</h2>
                <p className="text-secondary mb-0">{report.summary}</p>
            </div>
            {report.missingDocuments.length > 0 && (<div className="alert alert-danger mb-4">
                <div className="fw-bold mb-1">
                <i className="bi bi-file-earmark-x me-2"/>
                Missing Mandatory Documents
              </div>
                <ul className="mb-2">
                    {report.missingDocuments.map((docTitle) => (<li key={docTitle}>{docTitle}</li>))}
                </ul>
                <Link
                    to={`/citizen/applications/${application.id}/documents`}
                    className="btn btn-sm btn-danger"
                >
                Upload Missing Documents
              </Link>
            </div>)}
            <div className="js-card p-4 mb-4">
                <h2 className="h5 fw-bold mb-3">Checks Requiring Review</h2>
                <div className="d-flex flex-column gap-3">
                    {outstanding.map((finding) => {
                const style = finding.severity === 'high'
                    ? 'border-danger bg-danger-subtle text-danger-emphasis'
                    : finding.severity === 'medium'
                        ? 'border-warning bg-warning-subtle text-warning-emphasis'
                        : 'border-warning bg-warning-subtle text-warning-emphasis';
                return (<div key={finding.id} className={`p-3 rounded-3 border ${style}`}>
                        <div className="d-flex align-items-center justify-content-between gap-2 mb-1">
                            <span className="fw-bold">{finding.title}</span>
                            <span className="badge bg-white text-dark text-uppercase">
                                {finding.type.replace('_', ' ')}
                            </span>
                        </div>
                        <div className="small">{finding.description}</div>
                    </div>);
            })}
                </div>
            </div>
            <div className="js-card p-4 mb-4">
                <h2 className="h5 fw-bold">Passed Checks</h2>
                {passed.map(f => <div key={f.id} className="small text-success mb-2">✓ {f.title}: {f.description}</div>)}
                {!passed.length && <p className="text-muted mb-0">No passed checks recorded.</p>}
            </div>
            {(report.documents || []).map(d => <section key={d.documentId} className="js-card p-4 mb-3"><h2 className="h5">{application.documents.find(x => x.id === d.documentId)?.title || d.documentType || 'Document'} — AI review</h2><ApplicationDocumentScan report={d}/></section>)}
            <div className="js-card p-4">
                <h2 className="h5 fw-bold mb-3">Document OCR Verification Matrix</h2>
                <div className="table-responsive">
                    <table className="table table-hover align-middle mb-0">
                        <thead>
                            <tr>
                                <th>Document</th>
                                <th>Status</th>
                                <th>Confidence</th>
                                <th>Extracted Key Fields</th>
                            </tr>
                        </thead>
                        <tbody>
                            {application.documents.map((doc) => (<tr key={doc.id}>
                                <td>
                                    <div className="fw-semibold">{doc.title}</div>
                                    <div className="small text-muted">{doc.fileName}</div>
                                </td>
                                <td>
                                    <StatusBadge
                                        status={doc.status === "pending" ? (doc.processingStatus ?? doc.status) : doc.status}
                                        kind="document"
                                    />
                                </td>
                                <td>
                                    <strong>{doc.aiConfidence == null ? "Not available" : `${doc.aiConfidence}%`}</strong>
                                </td>
                                <td>
                                    {!doc.extractedFields.length && <span className="text-muted">No evidence-backed fields available</span>}
                                    {doc.extractedFields.map((ef) => (<div key={ef.field} className="small">
                                        <span className="text-muted">{ef.field}:</span>
                                        {' '}
                                        <strong className={ef.matches === true ? 'text-success' : ef.matches === false ? 'text-danger' : 'text-dark'}>
                                            {ef.extractedValue}
                                        </strong>
                                        {ef.matches === false && ef.formValue && (<span className="text-muted"> (Form: {ef.formValue})</span>)}
                                    </div>))}
                                </td>
                            </tr>))}
                        </tbody>
                    </table>
                </div>
            </div>
        </>)}
    </div>);
}
