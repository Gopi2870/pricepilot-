import { Activity, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { usePipelineHealth, useReplayPipelineDLQ } from "@/hooks/usePlatformIntelligence";

const STATUS_BADGE: Record<string, string> = {
  healthy: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300",
  degraded: "bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300",
  stale: "bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300",
};

export function AdminPipelinesPage() {
  const { data, isLoading, isError } = usePipelineHealth();
  const replay = useReplayPipelineDLQ();

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Data Pipelines &amp; Freshness SLAs
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Monitor provider feed freshness, quality pass rates, and replay failed dead-letter items.
          </p>
        </div>
        <Button
          type="button"
          onClick={() => replay.mutate()}
          isLoading={replay.isPending}
        >
          <RefreshCw className="mr-1.5 h-4 w-4" />
          Replay Due DLQ Items
        </Button>
      </div>

      {replay.data && (
        <div
          role="status"
          className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300"
        >
          Replay finished: {replay.data.recovered} recovered, {replay.data.rescheduled} rescheduled,{" "}
          {replay.data.poisoned} marked poison out of {replay.data.attempted} attempted.
        </div>
      )}

      {isLoading && (
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Loading pipeline health telemetry...
        </p>
      )}

      {isError && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/40 dark:text-amber-200">
          Could not load pipeline health right now. Confirm you are signed in with an admin account.
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <span className="text-xs text-slate-500 dark:text-slate-400">Monitored providers</span>
              <p className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
                {data.total_providers}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <span className="text-xs text-slate-500 dark:text-slate-400">Healthy</span>
              <p className="mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                {data.healthy_count}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <span className="text-xs text-slate-500 dark:text-slate-400">Degraded</span>
              <p className="mt-1 text-2xl font-bold text-amber-600 dark:text-amber-400">
                {data.degraded_count}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <span className="text-xs text-slate-500 dark:text-slate-400">Stale</span>
              <p className="mt-1 text-2xl font-bold text-rose-600 dark:text-rose-400">
                {data.stale_count}
              </p>
            </div>
          </div>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-3.5 text-sm font-semibold text-slate-900 dark:border-slate-800 dark:text-white">
              <Activity className="h-4 w-4 text-emerald-600" />
              Provider Freshness Breakdown
            </div>
            {data.providers.length === 0 ? (
              <p className="p-5 text-sm text-slate-600 dark:text-slate-300">
                No ingestion runs have been recorded in this session yet.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950 dark:text-slate-400">
                    <tr>
                      <th className="px-5 py-3">Provider</th>
                      <th className="px-5 py-3">Status</th>
                      <th className="px-5 py-3">Staleness</th>
                      <th className="px-5 py-3">Pass Rate</th>
                      <th className="px-5 py-3">DLQ Backlog</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {data.providers.map((prov) => (
                      <tr key={prov.provider}>
                        <td className="px-5 py-3 font-medium text-slate-900 dark:text-white">
                          {prov.provider}
                        </td>
                        <td className="px-5 py-3">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                              STATUS_BADGE[prov.status] ?? STATUS_BADGE.degraded
                            }`}
                          >
                            {prov.status}
                          </span>
                        </td>
                        <td className="px-5 py-3 text-slate-600 dark:text-slate-300">
                          {prov.staleness_minutes !== null
                            ? `${prov.staleness_minutes.toFixed(1)} min`
                            : "—"}
                        </td>
                        <td className="px-5 py-3 text-slate-600 dark:text-slate-300">
                          {prov.pass_rate !== null
                            ? `${Math.round(prov.pass_rate * 100)}%`
                            : "—"}
                        </td>
                        <td className="px-5 py-3 text-slate-600 dark:text-slate-300">
                          {prov.dlq_backlog}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
