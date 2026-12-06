import { getErrorMessage } from '../utils/errorMessages';
import { useEffect, useRef, useState } from 'react';
import type { ChangeEvent, DragEvent } from 'react';
import type { UploadedDocument } from '../types/document';
import type { DocumentRequirement } from '../types/service';
import { formatFileSize } from '../utils/helpers';
import { LoadingSpinner } from './LoadingSpinner';
import { StatusBadge } from './StatusBadge';
import { apiClient } from '../services/api';
import { Link } from 'react-router-dom';
interface DocumentUploadProps {
    requirement: DocumentRequirement;
    existingDocument?: UploadedDocument;
    onUpload: (requirement: DocumentRequirement, file: File) => Promise<void>;
    onRemove?: (documentId: string) => Promise<void>;
    disabled?: boolean;
    vaultOptions?: { id: string; fileName: string; officerReviewed: boolean }[];
    vaultScanning?: boolean;
    onRefreshVault?: () => Promise<void>;
    onReuse?: (walletId: string) => Promise<void>;
}
export function DocumentUpload({ requirement, existingDocument, onUpload, onRemove, disabled = false, vaultOptions = [], vaultScanning, onRefreshVault, onReuse }: DocumentUploadProps) {
    const inputRef = useRef<HTMLInputElement | null>(null);
    const [isDragging, setIsDragging] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [selectedVault, setSelectedVault] = useState('');
    const [reusing, setReusing] = useState(false);
    const [refreshingVault, setRefreshingVault] = useState(false);
    const busy = uploading || reusing || disabled;
    const selectedItem = vaultOptions.find(w => w.id === selectedVault);
    const handleReuse = async () => {
        if (!selectedItem || !onReuse || busy) return;
        if (!window.confirm(`${existingDocument ? 'Replace this attachment with' : 'Attach'} ${selectedItem.fileName} for ${requirement.title}? A copy will be shared with the reviewing officer.`)) return;
        setError(null);
        setReusing(true);
        try {
            await onReuse(selectedItem.id);
            setSelectedVault('');
        } catch (err) {
            setError(getErrorMessage(err, 'Unable to attach this vault document. Check compatibility and try again.'));
        } finally {
            setReusing(false);
        }
    };
    const [error, setError] = useState<string | null>(null);
    const [showPreview, setShowPreview] = useState(false);
    const [securePreviewUrl, setSecurePreviewUrl] = useState<string | null>(null);
    const [previewLoading, setPreviewLoading] = useState(false);
    useEffect(() => {
        let active = true;
        let objectUrl: string | null = null;
        if (showPreview && existingDocument?.id) {
            setPreviewLoading(true);
            apiClient.get(`/documents/${existingDocument.id}/file`, { responseType: 'blob' })
                .then(({ data }) => {
                objectUrl = URL.createObjectURL(data);
                if (active)
                    setSecurePreviewUrl(objectUrl);
            })
                .catch(err => {
                if (active)
                    setError(getErrorMessage(err, 'Secure preview could not be loaded.'));
            })
                .finally(() => {
                if (active)
                    setPreviewLoading(false);
            });
        }
        else {
            setSecurePreviewUrl(null);
        }
        return () => {
            active = false;
            if (objectUrl)
                URL.revokeObjectURL(objectUrl);
        };
    }, [showPreview, existingDocument?.id]);
    const handleFile = async (file: File) => {
        if (busy) return;
        setError(null);
        const maxBytes = requirement.maxSizeMb * 1024 * 1024;
        if (file.size > maxBytes) {
            setError(`File exceeds maximum size of ${requirement.maxSizeMb} MB.`);
            return;
        }
        setUploading(true);
        try {
            await onUpload(requirement, file);
        }
        catch (err) {
            setError(getErrorMessage(err, 'Upload failed.'));
        }
        finally {
            setUploading(false);
        }
    };
    const onInputChange = (e: ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            void handleFile(file);
        }
        e.target.value = '';
    };
    const onDrop = (e: DragEvent<HTMLDivElement>) => {
        e.preventDefault();
        setIsDragging(false);
        const file = e.dataTransfer.files?.[0];
        if (file) {
            void handleFile(file);
        }
    };
    return (<div className="js-card p-3 mb-3">
        <div className="d-flex flex-column flex-md-row align-items-md-start justify-content-between gap-2 mb-2">
            <div>
                <div className="d-flex align-items-center gap-2 flex-wrap">
                    <h6 className="fw-bold mb-0">{requirement.title}</h6>
                    {requirement.mandatory ? (<span className="badge bg-danger-subtle text-danger">Mandatory</span>) : (<span className="badge bg-secondary-subtle text-secondary">Optional</span>)}
                    {existingDocument && <StatusBadge
                        status={existingDocument.status === "pending" ? (existingDocument.processingStatus ?? existingDocument.status) : existingDocument.status}
                        kind="document"
                    />}
                </div>
                <p className="small text-muted mb-1 mt-1">{requirement.description}</p>
                <div className="small text-secondary">
            Accepted: <strong>
                        {[...new Set(requirement.acceptedFormats.flatMap(f => f.toLowerCase() === 'jpg' ? ['jpg', 'jpeg'] : [f]))].join(', ')}
                    </strong> · Max{' '}
            <strong>{requirement.maxSizeMb} MB</strong>
          </div>
            </div>
        </div>
        {error && (<div className="alert alert-danger py-2 px-3 small mb-2">
            <i className="bi bi-exclamation-circle me-1"/>
            {error}
        </div>)}
        {existingDocument ? (<div className="border rounded-3 p-3 bg-light">
            <div className="d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-2">
                <div className="d-flex align-items-center gap-3">
                    <div className="fs-3 text-primary">
                        <i className="bi bi-file-earmark-check-fill"/>
                    </div>
                    <div>
                        <div className="fw-semibold text-dark">{existingDocument.fileName}</div>
                        <div className="small text-muted">
                  {formatFileSize(existingDocument.fileSizeBytes)} · Extraction confidence:{' '}
                  <strong>
                                {existingDocument.aiConfidence == null ? "Not available" : `${existingDocument.aiConfidence}%`}
                            </strong>
                </div>
                        <div className="small text-secondary mt-1">{existingDocument.aiNotes}</div>
                    </div>
                </div>
                <div className="d-flex flex-wrap gap-2">
                    <button
                        type="button"
                        className="btn btn-sm btn-outline-primary"
                        onClick={() => setShowPreview((prev) => !prev)}
                    >
                        <i className={`bi ${showPreview ? 'bi-eye-slash' : 'bi-eye'} me-1`}/>
                        {showPreview ? 'Hide Preview' : 'Preview'}
                    </button>
                    <button
                        type="button"
                        className="btn btn-sm btn-outline-secondary"
                        onClick={() => inputRef.current?.click()}
                        disabled={busy}
                    >
                <i className="bi bi-arrow-repeat me-1"/>
                Replace
              </button>
                    {onRemove && (<button
                        type="button"
                        className="btn btn-sm btn-outline-danger"
                        onClick={() => {
                            setError(null);
                            void onRemove(existingDocument.id).catch(err => setError(getErrorMessage(err, 'Unable to remove document.')));
                        }}
                        disabled={busy}
                    >
                        <i className="bi bi-trash"/>
                    </button>)}
                </div>
            </div>
            {showPreview && (<div className="mt-3 pt-3 border-top">
                {previewLoading ? <div className="small text-muted">Loading secure preview…</div> : securePreviewUrl ? (existingDocument.mimeType.startsWith('image/') ? <div className="text-center">
                    <img
                        src={securePreviewUrl}
                        alt={existingDocument.title}
                        className="img-fluid rounded border shadow-sm"
                        style={{ maxHeight: 320, objectFit: 'contain' }}
                    />
                </div> : existingDocument.mimeType === 'application/pdf' ? <iframe
                    title={`Preview ${existingDocument.title}`}
                    src={securePreviewUrl}
                    className="w-100 border rounded"
                    style={{ height: 420 }}
                /> : <a
                    href={securePreviewUrl}
                    target="_blank"
                    rel="noreferrer"
                >Open secure document preview</a>) : <div className="small text-muted">Preview unavailable.</div>}
            </div>)}
        </div>) : (<div
            className={`js-dropzone ${isDragging ? 'dragging' : ''}`}
            onClick={() => !busy && inputRef.current?.click()}
            onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={onDrop}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
                if (!busy && (e.key === 'Enter' || e.key === ' '))
                    inputRef.current?.click();
            }}
        >
            {uploading ? (<LoadingSpinner compact message="Uploading document..."/>) : (<>
                <i className="bi bi-cloud-arrow-up fs-2 text-primary d-block mb-2"/>
                <div className="fw-semibold text-dark">
                Drag and drop file here, or <span className="text-primary text-decoration-underline">browse</span>
              </div>
                <div className="small text-muted mt-1">
                Use a clear, complete document. The AI check runs after upload.
              </div>
            </>)}
        </div>)}
        {onReuse && <div className="border rounded-3 p-3 mt-3">
            <div className="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-2">
                <div className="fw-semibold"><i className="bi bi-folder-check me-2"/>Select from Document Vault</div>
                <div className="d-flex gap-2 align-items-center">
                    <Link to="/citizen/wallet" target="_blank" rel="noopener noreferrer" className="small">Open vault</Link>
                    {onRefreshVault && <button type="button" className="btn btn-sm btn-outline-secondary" disabled={busy || refreshingVault} onClick={async () => {
                        setRefreshingVault(true);
                        try { await onRefreshVault(); setError(null); }
                        catch (err) { setError(getErrorMessage(err, 'Unable to refresh vault documents.')); }
                        finally { setRefreshingVault(false); }
                    }}>Refresh</button>}
                </div>
            </div>
            <div className="d-flex flex-column flex-sm-row gap-2">
                <select aria-label={`Vault document for ${requirement.title}`} className="form-select" value={selectedItem?.id || ''} disabled={busy || !vaultOptions.length} onChange={e => setSelectedVault(e.target.value)}>
                    <option value="">{vaultOptions.length ? 'Choose a compatible document' : 'No compatible vault documents yet'}</option>
                    {vaultOptions.map(w => <option key={w.id} value={w.id}>{w.fileName}{w.officerReviewed ? ' (previous officer review)' : ' (AI screened)'}</option>)}
                </select>
                <button type="button" className="btn btn-outline-primary text-nowrap" disabled={busy || !selectedItem} onClick={() => void handleReuse()}>{reusing ? 'Attaching…' : existingDocument ? 'Replace from vault' : 'Use document'}</button>
            </div>
            <div className="small text-secondary mt-2">{vaultScanning ? 'Vault scans are in progress. Compatible documents will appear after processing.' : 'A document may be used for multiple requirements when it matches each one. Each attachment receives its own application review.'}</div>
        </div>}
        <input
            ref={inputRef}
            type="file"
            className="d-none"
            accept={requirement.acceptedFormats.flatMap(f => f.toLowerCase().replace(/^\./, '') === 'jpg' ? ['.jpg', '.jpeg'] : ['.' + f.replace(/^\./, '')]).join(',')}
            disabled={busy}
            onChange={onInputChange}
        />
    </div>);
}
