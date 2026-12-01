import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { ErrorBox, SeverityBadge, StatusBadge, formatTime, useLoad } from "../components";

const ACTION_LABEL = {
  INVESTIGATING: "Start investigating",
  RESOLVED: "Mark resolved",
  FALSE_POSITIVE: "Mark false positive",
};

function Field({ label, children }) {
  return (
    <div>
      <div className="label">{label}</div>
      <div className="text-sm text-slate-800">{children || "—"}</div>
    </div>
  );
}

export default function AlertDetail() {
  const { id } = useParams();
  const { data: loaded, error } = useLoad(() => api(`/api/alerts/${id}`), [id]);
  const [updated, setUpdated] = useState(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");
  const alert = updated && String(updated.id) === id ? updated : loaded;

  async function change(body) {
    setBusy(true);
    setActionError("");
    try {
      setUpdated(await api(`/api/alerts/${id}`, { method: "PATCH", json: body }));
      setNote("");
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (error) return <ErrorBox error={error} />;
  if (!alert) return <div className="text-sm text-slate-500">Loading…</div>;
  const technique = alert.rule.technique;
  const extra = Object.entries(alert.evidence).filter(
    ([key]) => !["sample_lines", "recommendation", "technique", "peak", "threshold", "window_seconds"].includes(key),
  );

  return (
    <>
      <Link to="/alerts" className="text-sm font-medium text-sky-700 hover:underline">← All alerts</Link>
      <div className="mb-6 mt-3 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <SeverityBadge value={alert.severity} />
            <StatusBadge value={alert.status} />
            <span className="text-xs text-slate-500">Alert #{alert.id}</span>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{alert.title}</h1>
          <p className="mt-1 max-w-3xl text-sm text-slate-600">{alert.description}</p>
        </div>
      </div>
      <ErrorBox error={actionError} />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="card grid gap-4 p-5 sm:grid-cols-3">
            <Field label="Source IP"><span className="font-mono">{alert.source_ip}</span></Field>
            <Field label="Account">{alert.username}</Field>
            <Field label="Events">{alert.event_count}</Field>
            <Field label="First seen">{formatTime(alert.first_seen)}</Field>
            <Field label="Last seen">{formatTime(alert.last_seen)}</Field>
            <Field label="Rule">
              {alert.rule.name} (threshold {alert.evidence.threshold} in {alert.evidence.window_seconds} s, peak {alert.evidence.peak})
            </Field>
            {extra.map(([key, value]) => (
              <div key={key} className="sm:col-span-3">
                <Field label={key.replace("_", " ")}>
                  <span className="font-mono text-xs">
                    {Array.isArray(value) ? value.join(", ") : Object.entries(value).map(([k, v]) => `${k}: ${v}`).join(", ")}
                  </span>
                </Field>
              </div>
            ))}
          </section>

          <section className="card overflow-hidden">
            <h2 className="px-5 py-4 text-sm font-semibold text-slate-900">Evidence ({alert.events.length} log lines)</h2>
            <div className="max-h-[420px] overflow-auto border-t border-slate-100 bg-slate-950 px-5 py-4">
              {alert.events.map((event) => (
                <div key={event.id} className="whitespace-pre-wrap break-words font-mono text-xs leading-6 text-slate-200">
                  <span className="mr-3 select-none text-slate-500">#{event.line_number}</span>
                  {event.raw}
                </div>
              ))}
            </div>
          </section>
        </div>

        <div className="space-y-6">
          <section className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-900">MITRE ATT&amp;CK</h2>
            <a href={technique.url} target="_blank" rel="noreferrer"
               className="font-mono text-sm font-semibold text-sky-700 hover:underline">{technique.id}</a>
            <div className="text-sm text-slate-800">{technique.name}</div>
            <div className="text-xs text-slate-500">Tactic: {technique.tactic}</div>
            <h2 className="mb-2 mt-5 text-sm font-semibold text-slate-900">Recommended response</h2>
            <p className="text-sm text-slate-700">{alert.rule.recommendation}</p>
          </section>

          <section className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-900">Triage</h2>
            {alert.allowed_transitions.length === 0 ? (
              <p className="mb-4 text-sm text-slate-500">This alert is closed.</p>
            ) : (
              <div className="mb-4 flex flex-col gap-2">
                {alert.allowed_transitions.map((target) => (
                  <button key={target} disabled={busy}
                          className={target === "FALSE_POSITIVE" ? "btn-secondary" : "btn-primary"}
                          onClick={() => change({ status: target, notes: note || undefined })}>
                    {ACTION_LABEL[target]}
                  </button>
                ))}
              </div>
            )}
            <label className="label" htmlFor="note">Note</label>
            <textarea id="note" rows={3} className="input mb-2" maxLength={2000} value={note}
                      onChange={(e) => setNote(e.target.value)} placeholder="What did you check?" />
            <button className="btn-secondary w-full" disabled={busy || !note.trim()}
                    onClick={() => change({ status: alert.status, notes: note })}>
              Add note
            </button>
            {alert.notes && (
              <pre className="mt-4 whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-xs text-slate-700">{alert.notes}</pre>
            )}
          </section>
        </div>
      </div>
    </>
  );
}
