import { getErrorMessage } from '../../utils/errorMessages';
import { useEffect, useState } from 'react';
import { applicationService } from '../../services/applicationService';
import type { TimelineEvent } from '../../types/application';
import { formatDateTime } from '../../utils/helpers';
export function OfficerCaseTimeline({ applicationId }: {
    applicationId: string;
}) {
    const [events, setEvents] = useState<TimelineEvent[]>([]);
    const [error, setError] = useState<string | null>(null);
    const [loading, setLoading] = useState(true);
    useEffect(() => {
        let active = true;
        applicationService.getApplicationTimeline(applicationId)
            .then((data) => {
            if (active)
                setEvents(data || []);
        })
            .catch((err) => {
            if (active)
                setError(getErrorMessage(err, 'Timeline unavailable.'));
        })
            .finally(() => {
            if (active)
                setLoading(false);
        });
        return () => {
            active = false;
        };
    }, [applicationId]);
    return <section className="js-card p-4 mb-4" aria-labelledby="case-timeline-heading">
        <h2 id="case-timeline-heading" className="h5 fw-bold mb-3"><i className="bi bi-clock-history me-2 text-primary"/>Verification & Case History</h2>
        {loading && <div className="small text-muted">Loading case history…</div>}
        {error && <div className="alert alert-warning small mb-2">{error}</div>}
        {!loading && !error && events.length === 0 && <div className="small text-muted">No history events are available.</div>}
        <ol className="list-unstyled mb-0">
            {events.map((event) => <li key={event.id} className="border-start border-2 ps-3 pb-3 position-relative">
                <span className={`badge me-2 ${event.state === 'danger' ? 'bg-danger' : event.state === 'warning' ? 'bg-warning text-dark' : 'bg-success'}`}>
                    {event.state}
                </span>
                <div className="fw-semibold">{event.stage}</div>
                <div className="small text-muted">{formatDateTime(event.timestamp)} · {event.actor}</div>
                <div className="small mt-1">{event.description}</div>
            </li>)}
        </ol>
    </section>;
}
