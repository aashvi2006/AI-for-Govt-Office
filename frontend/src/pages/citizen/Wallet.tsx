import { getErrorMessage } from '../../utils/errorMessages';
import { useEffect, useState } from 'react';
import { apiClient } from '../../services/api';
import type { Application } from '../../types/application';
export interface WalletItem {
    id: string;
    documentType: string;
    fileName: string;
    reviewedAt: string;
    sourceDocumentId: string;
}
export function Wallet() {
    const [items, setItems] = useState<WalletItem[]>([]);
    const [apps, setApps] = useState<Application[]>([]);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    async function refresh() {
        const [w, a] = await Promise.all([apiClient.get<WalletItem[]>('/wallet'), apiClient.get<Application[]>('/applications/my')]);
        setItems(w.data);
        setApps(a.data);
    }
    useEffect(() => {
        void refresh().catch(err => setError(getErrorMessage(err, 'Unable to load wallet.')));
    }, []);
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
        <h1 className="h3">My document wallet</h1>
        <p className="text-secondary">Save officer-reviewed documents from approved applications and reuse them with your permission. This is not a government-issued digital identity. Each new application still requires review.</p>
        {error && <div
            role="alert"
            className="alert alert-danger"
        >{error}</div>}
        <section className="js-card p-4 mb-3">
            <h2 className="h5">Saved documents</h2>
            {items.length === 0 && <p>No saved documents yet.</p>}
            {items.map(i => <div
                key={i.id}
                className="d-flex align-items-center justify-content-between border-bottom py-3"
            >
                <div>
                    <strong>{i.fileName}</strong>
                    <div className="small text-secondary">{i.documentType} · Officer-reviewed source</div>
                </div>
                <button
                    className="btn btn-outline-danger btn-sm"
                    disabled={busy}
                    onClick={() => {
                        if (window.confirm('Revoke future reuse? Copies already submitted to offices are retained.'))
                            void action(() => apiClient.delete(`/wallet/${i.id}`));
                    }}
                >Revoke</button>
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
