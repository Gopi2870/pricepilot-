import { DollarSign, MousePointerClick, TrendingUp, Users } from "lucide-react";
import { useCombinedRevenue } from "@/hooks/usePlatformIntelligence";

export function AdminRevenuePage() {
  const { data, isLoading, isError } = useCombinedRevenue();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Revenue &amp; Affiliate Attribution
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
          Track recurring subscription revenue alongside affiliate click and conversion performance.
        </p>
      </div>

      {isLoading && (
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Loading revenue and attribution metrics...
        </p>
      )}

      {isError && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/40 dark:text-amber-200">
          Could not load revenue metrics right now. Please confirm you are signed in as an admin.
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Monthly Recurring Revenue</span>
                <DollarSign className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
                ${data.mrr_usd.toFixed(2)}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                ARR ${data.arr_usd.toFixed(2)}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Active Subscriptions</span>
                <Users className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
                {data.active_subscriptions}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Pro &amp; Team plans
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Affiliate Commission</span>
                <TrendingUp className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                ${data.affiliate_commission_usd.toFixed(2)}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {data.affiliate_conversions} attributed conversion(s)
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Affiliate Clicks</span>
                <MousePointerClick className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
                {data.affiliate_clicks}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {(data.conversion_rate * 100).toFixed(1)}% conversion rate
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
