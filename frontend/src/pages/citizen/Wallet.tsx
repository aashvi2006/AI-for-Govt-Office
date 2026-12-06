import { getErrorMessage } from '../../utils/errorMessages';
import { useEffect, useState } from 'react';
import { apiClient } from '../../services/api';
import { DocumentScanReport, type ScanReport } from '../../components/DocumentScanReport';
import type { Application } from '../../types/application';
export interface WalletItem {
    id: string;
    documentType: string;
    fileName: string;
    fileSizeBytes?: number;
    reviewedAt: string | null;
    sourceDocumentId: string | null;
    officerReviewed: boolean;
    scanStatus: string;
    compatibleTypes: string[];
    report?: ScanReport;
}
export function Wallet() {
    const [items, setItems] = useState<WalletItem[]>([]);
    const [apps, setApps] = useState<Application[]>([]);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    const [file, setFile] = useState<File | null>(null);
    const [consent, setConsent] = useState(false);
    const [fileKey, setFileKey] = useState(0);
    const scanning = items.some(i => ['queued', 'running'].includes(i.scanStatus));
    async function refresh() {
        const [w, a] = await Promise.all([apiClient.get<WalletItem[]>('/wallet'), apiClient.get<Application[]>('/applications/my')]);
        setItems(w.data);
        setApps(a.data);
    }
    useEffect(() => {
        void refresh().catch(err => setError(getErrorMessage(err, 'Unable to load wallet.')));
    }, []);
    useEffect(() => {
        if (!scanning) return;
        let active = true;
        let fetching = false;
        const timer = window.setInterval(async () => {
            if (fetching || busy) return;
            fetching = true;
            try { const r = await apiClient.get<WalletItem[]>('/wallet'); if (active) setItems(r.data); }
            catch (err) { if (active) setError(getErrorMessage(err, 'Unable to refresh scan status.')); }
            finally { fetching = false; }
        }, 2500);
        return () => { active = false; window.clearInterval(timer); };
    }, [scanning, busy]);
    async function action(fn: () => Promise<unknown>) {
        setBusy(true);
        setError('');
        try {
            await fn();
            await refresh();
        }
        catch (err) {
            setError(getErrorMessage(err, 'Wallet action failed. Check document eligibility and try again.'));
        }
        finally {
            setBusy(false);
        }
    }
    const available = apps.filter(a => a.status === 'approved').flatMap(a => a.documents.filter(d => d.status === 'verified' && !items.some(i => i.sourceDocumentId === d.id)));
    return <div className="mx-auto" style={{ maxWidth: 960 }}>
        <h1 className="h3">My document vault</h1>
        <p className="text-secondary">Upload documents once, review AI-extracted text and feedback, and reuse compatible documents with your permission. AI scanning does not authenticate a document; every new application still requires officer review.</p>
        {error && <div
            role="alert"
            className="alert alert-danger"
        >{error}</div>}
        <section className="js-card p-4 mb-3">
            <h2 className="h5">Upload and scan a document</h2>
            <input key={fileKey} type="file" className="form-control mb-2" accept=".pdf,.png,.jpg,.jpeg,.webp" aria-label="Select document" onChange={e => setFile(e.target.files?.[0] || null)} />
            <p className="small text-secondary">PDF or image, up to 10 MB. Only use documents you are authorized to share. Extracted text may be sent to the configured Gemini AI provider for processing.</p>
            <label className="form-check mb-3"><input className="form-check-input" type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> I consent to storage and AI processing of this document.</label>
            <button className="btn btn-gov-primary" disabled={busy || !file || !consent} onClick={() => { if (!file) return; void action(async () => { const data = new FormData(); data.append('file', file); data.append('consent', 'true'); await apiClient.post('/wallet/upload', data); setFile(null); setFileKey(k => k+1); setConsent(false); }); }}>Upload and scan</button>
        </section>
        <section className="js-card p-4 mb-3">
            <h2 className="h5">Saved documents</h2>
            {items.length === 0 && <p>No saved documents yet.</p>}
            {items.map(i => <div key={i.id} className="border-bottom py-3">
                <div className="d-flex flex-wrap align-items-center justify-content-between gap-2">
                    <div><strong>{i.fileName}</strong><div className="small text-secondary">{i.documentType} · {i.officerReviewed ? 'Officer-reviewed source · ' : ''}{i.scanStatus.replaceAll('_', ' ')}</div></div>
                    <div className="d-flex flex-wrap gap-2">
                        <button className="btn btn-outline-secondary btn-sm" disabled={busy} onClick={() => void action(async () => { const r = await apiClient.get<Blob>(`/wallet/${i.id}/file`, {responseType: 'blob'}); const url = URL.createObjectURL(r.data); const a = document.createElement('a'); a.href = url; a.download = i.fileName; a.click(); window.setTimeout(() => URL.revokeObjectURL(url), 30000); })}>Download original</button>
                        <button className="btn btn-outline-primary btn-sm" disabled={busy || ['queued','running'].includes(i.scanStatus)} onClick={() => { if (window.confirm('Send extracted text to the configured AI provider for another scan?')) void action(() => apiClient.post(`/wallet/${i.id}/scan`, { consent: true })); }}>Scan again</button>
                        <button className="btn btn-outline-danger btn-sm" disabled={busy} onClick={() => { if (window.confirm('Remove this document from the vault? Copies already submitted to offices are retained.')) void action(() => apiClient.delete(`/wallet/${i.id}`)); }}>Remove</button>
                    </div>
                </div>
                {i.scanStatus === 'failed' && <p className="text-danger small mt-2">Scan did not complete. Retry or upload the document directly in an application for manual review.</p>}
                {i.compatibleTypes?.length > 0 && <p className="small mt-2">Available for reuse: {i.compatibleTypes.join(', ')}</p>}
                {i.report && Object.keys(i.report).length > 0 && <DocumentScanReport report={i.report} />}
            </div>)}
        </section>
        <section className="js-card p-4">
            <h2 className="h5">Available to save</h2>
            {available.length === 0 && <p>Complete an application and have an officer verify its documents to unlock reuse.</p>}
            {available.map(d => <div
                key={d.id}
                className="d-flex align-items-center justify-content-between border-bottom py-3"
            >
                <span>{d.title} · {d.fileName}</span>
                <button
                    className="btn btn-gov-primary btn-sm"
                    disabled={busy}
                    onClick={() => {
                        if (window.confirm('Save a separate copy in your personal wallet for future applications?'))
                            void action(() => apiClient.post(`/wallet/save/${d.id}`, { consent: true }));
                    }}
                >Save to wallet</button>
            </div>)}
        </section>
    </div>;
}
