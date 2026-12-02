import { Bot } from "lucide-react";

export type TriageReport = {
  source: "local-model" | "playbook";
  evidence: {
    alert_id: number;
    event_id: number;
    severity: string;
    status: string;
    mitre_technique: string | null;
    risk_score: number;
  };
  advice: {
    summary: string;
    next_checks: string[];
    missing_evidence: string[];
  };
};

export default function MrBotPanel({
  alertId,
  report,
  error,
  onClose,
}: {
  alertId: number;
  report: TriageReport | null;
  error: boolean;
  onClose: () => void;
}) {
  return (
    <section aria-labelledby="mr-bot-title" className="rounded-2xl border border-cyan-300/30 bg-slate-900 p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="mr-bot-title" className="flex items-center gap-2 text-xl font-semibold text-white">
            <Bot aria-hidden="true" className="text-cyan-300" />
            Mr Bot
          </h2>
          <p className="mt-1 text-sm text-slate-300">Triage for alert #{alertId}</p>
        </div>
        <button type="button" onClick={onClose} className="rounded-lg border border-slate-500 px-3 py-2 text-sm">
          Close triage
        </button>
      </div>
      {!report && !error && <p role="status" className="mt-4">Preparing the triage brief…</p>}
      {error && <p role="alert" className="mt-4 text-red-300">Triage is unavailable. Try again from the alert row.</p>}
      {report && (
        <div aria-live="polite" className="mt-5 space-y-4 text-sm text-slate-200">
          <p className="text-cyan-200">{report.source === "local-model" ? "Local AI triage" : "Offline triage playbook"}</p>
          <p>{report.advice.summary}</p>
          <dl className="grid gap-3 rounded-xl bg-slate-950 p-4 sm:grid-cols-2 lg:grid-cols-4">
            <div><dt className="text-slate-400">Event</dt><dd>#{report.evidence.event_id}</dd></div>
            <div><dt className="text-slate-400">Severity</dt><dd>{report.evidence.severity}</dd></div>
            <div><dt className="text-slate-400">Risk score</dt><dd>{report.evidence.risk_score}</dd></div>
            <div><dt className="text-slate-400">MITRE technique</dt><dd>{report.evidence.mitre_technique ?? "Unassigned"}</dd></div>
          </dl>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <h3 className="font-semibold text-white">Next checks</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5">
                {report.advice.next_checks.map((check, index) => <li key={index}>{check}</li>)}
              </ul>
            </div>
            <div>
              <h3 className="font-semibold text-white">Missing evidence</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5">
                {report.advice.missing_evidence.map((item, index) => <li key={index}>{item}</li>)}
              </ul>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
