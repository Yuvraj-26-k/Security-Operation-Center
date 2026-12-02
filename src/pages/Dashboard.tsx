import { Link } from "react-router-dom";
import KPIGrid from "../components/dashboard/KPIGrid";
import RecentEvents from "../components/dashboard/RecentEvents";
import ThreatOverview from "../components/dashboard/ThreatOverview";
import LiveClock from "../components/widgets/LiveClock";

export default function Dashboard() {
  return (
    <div className="space-y-8">
      <section
        aria-labelledby="dashboard-heading"
        className="overflow-hidden rounded-3xl border border-cyan-300/20 bg-linear-to-br from-slate-950 via-slate-900 to-cyan-950 p-6 sm:p-10"
      >
        <div className="flex flex-col items-start gap-6 lg:flex-row lg:justify-between">
          <div>
            <h1
              id="dashboard-heading"
              className="max-w-xl text-3xl font-bold tracking-tight text-white sm:text-5xl"
            >
              Security Operations Center
            </h1>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-slate-300 sm:text-base">
              Review security telemetry, investigate alerts, and trace activity back to event logs.
            </p>
          </div>
          <LiveClock />
        </div>
        <nav aria-label="Investigation shortcuts" className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/alerts"
            className="rounded-lg bg-cyan-200 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-100 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-cyan-200"
          >
            Review alerts
          </Link>
          <Link
            to="/logs"
            className="rounded-lg border border-slate-400 px-4 py-2 text-sm font-semibold text-white hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-cyan-200"
          >
            Explore event logs
          </Link>
        </nav>
      </section>

      <KPIGrid />
      <ThreatOverview />
      <RecentEvents />
    </div>
  );
}
