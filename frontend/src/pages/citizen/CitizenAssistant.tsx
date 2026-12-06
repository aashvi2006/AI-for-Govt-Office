import { getErrorMessage } from '../../utils/errorMessages';
import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { apiClient } from '../../services/api';
import { applicationService } from '../../services/applicationService';
import type { Application } from '../../types/application';
import { useLanguage, translations } from '../../context/LanguageContext';
interface Source {
    id: string;
    title: string;
    type: string;
}
interface Message {
    role: 'user' | 'assistant';
    text: string;
    sources?: Source[];
}
export function CitizenAssistant() {
    const { language } = useLanguage();
    const t = translations[language];
    const [messages, setMessages] = useState<Message[]>([{ role: 'assistant', text: t.welcome }]);
    const [question, setQuestion] = useState('');
    const [apps, setApps] = useState<Application[]>([]);
    const [selected, setSelected] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const listRef = useRef<HTMLDivElement>(null);
    useEffect(() => {
        void applicationService.getMyApplications().then(setApps).catch(err => setError(getErrorMessage(err, 'Unable to load your applications.')));
    }, []);
    useEffect(() => {
        if (listRef.current)
            listRef.current.scrollTop = listRef.current.scrollHeight;
    }, [messages, busy]);
    function voiceInput() {
        const w = window as any;
        const Speech = w.SpeechRecognition || w.webkitSpeechRecognition;
        if (!Speech) {
            setError(language === 'hi' ? 'इस ब्राउज़र में आवाज़ से इनपुट उपलब्ध नहीं है।' : 'Voice input is not supported in this browser.');
            return;
        }
        const recognition = new Speech();
        recognition.lang = language === 'hi' ? 'hi-IN' : 'en-IN';
        recognition.interimResults = false;
        recognition.onresult = (ev: any) => setQuestion((ev.results?.[0]?.[0]?.transcript || ''));
        recognition.onerror = () => setError(language === 'hi' ? 'आवाज़ पहचानने में समस्या हुई।' : 'Voice recognition failed.');
        recognition.start();
    }
    function speak(text: string) {
        const synth = window.speechSynthesis;
        if (!synth)
            return;
        synth.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = language === 'hi' ? 'hi-IN' : 'en-IN';
        synth.speak(utterance);
    }
    async function submit(e: FormEvent) {
        e.preventDefault();
        const q = question.trim();
        if (!q || busy)
            return;
        setError('');
        setMessages(m => [...m, { role: 'user', text: q }]);
        setQuestion('');
        setBusy(true);
        try {
            const { data } = await apiClient.post('/assistant/chat', { message: q, application_id: selected || null, language });
            setMessages(m => [...m, { role: 'assistant', text: data.answer, sources: data.sources || [] }]);
        }
        catch (err: any) {
            setError(getErrorMessage(err, t.error));
        }
        finally {
            setBusy(false);
        }
    }
    return <div className="container-fluid" style={{ maxWidth: 1000 }}>
        <div className="mb-3">
            <h1 className="h3 fw-bold" tabIndex={-1}>
                <i
                    className="bi bi-chat-dots me-2 text-primary"
                    aria-hidden="true"
                />
                {t.assistantTitle}
            </h1>
            <p className="text-muted">{t.description}</p>
        </div>
        <div className="js-card p-3 mb-3">
            <label className="form-label fw-semibold" htmlFor="assistant-app">{t.context}</label>
            <select
                id="assistant-app"
                className="form-select"
                value={selected}
                onChange={e => setSelected(e.target.value)}
            >
                <option value="">{t.catalogue}</option>
                {apps.map(a => <option
                    key={a.id}
                    value={a.id}
                >{a.referenceNumber} — {a.serviceName} ({a.status.replaceAll('_', ' ')})</option>)}
            </select>
            <small className="text-muted d-block mt-2">{t.contextHint}</small>
        </div>
        <div className="js-card p-3" style={{ minHeight: 420 }}>
            <div
                ref={listRef}
                className="d-flex flex-column gap-3 mb-3"
                style={{ maxHeight: 440, overflowY: 'auto' }}
                role="log"
                aria-live="polite"
                aria-label="Conversation"
                aria-relevant="additions text"
            >
                {messages.map((m, i) => <div
                    key={i}
                    className={`p-3 rounded ${m.role === 'user' ? 'bg-primary text-white align-self-end' : 'bg-light align-self-start'}`}
                    style={{ maxWidth: '92%', whiteSpace: 'pre-wrap' }}
                >
                    <div className="small fw-semibold mb-1">{m.role === 'user' ? 'You' : 'JanSahayak'}</div>
                    {m.text}
                    {m.sources?.length ? <div className="mt-2 small border-top pt-2">
                        <strong>{language === 'hi' ? 'स्रोत:' : 'Sources:'}</strong>
                        {m.sources.map(s => <div key={s.id}>{s.title}</div>)}
                    </div> : null}
                    {m.role === 'assistant' && <button
                        type="button"
                        className="btn btn-sm btn-outline-secondary mt-2"
                        onClick={() => speak(m.text)}
                        aria-label={t.speak}
                    >
                        <i
                            className="bi bi-volume-up me-1"
                            aria-hidden="true"
                        />
                        {t.speak}
                    </button>}
                </div>)}
            </div>
            {busy && <div className="text-muted small mb-2" role="status">
                <span
                    className="spinner-border spinner-border-sm me-2"
                    aria-hidden="true"
                />
                {t.retrieving}
            </div>}
            {error && <div
                className="alert alert-danger"
                role="alert"
            >{error}</div>}
            <form onSubmit={submit} className="d-flex flex-column flex-sm-row gap-2">
                <label
                    htmlFor="assistant-question"
                    className="visually-hidden"
                >{t.placeholder}</label>
                <textarea
                    id="assistant-question"
                    className="form-control"
                    rows={2}
                    maxLength={1500}
                    value={question}
                    onChange={e => setQuestion(e.target.value)}
                    placeholder={t.placeholder}
                    disabled={busy}
                    aria-describedby="assistant-char-count"
                />
                <div className="d-flex gap-2 align-self-sm-end">
                    <button
                        type="button"
                        className="btn btn-outline-secondary"
                        onClick={voiceInput}
                        aria-label={t.voice}
                        title={t.voice}
                    >
                        <i
                            className="bi bi-mic"
                            aria-hidden="true"
                        />
                    </button>
                    <button
                        className="btn btn-gov-primary"
                        type="submit"
                        disabled={busy || !question.trim()}
                    >
                        <i
                            className="bi bi-send me-1"
                            aria-hidden="true"
                        />
                        {t.send}
                    </button>
                </div>
            </form>
            <div
                id="assistant-char-count"
                className="small text-muted text-end mt-1"
            >{question.length}/1500</div>
        </div>
        <div className="alert alert-info mt-3 small" role="note">
            <i
                className="bi bi-info-circle me-2"
                aria-hidden="true"
            />
            {t.disclaimer}
        </div>
    </div>;
}
