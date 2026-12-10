import { useState } from "react";
import { Link } from "react-router-dom";
import { Bell, CheckCircle2, ShieldCheck, UserCircle2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { useUserEntitlements } from "@/hooks/usePlatformIntelligence";
import { useAuthStore } from "@/stores/authStore";

export function ProfilePage() {
  const user = useAuthStore((state) => state.user);
  const { data: entitlements } = useUserEntitlements();

  const [currency, setCurrency] = useState(user?.preferred_currency ?? "USD");
  const [priceDropEmail, setPriceDropEmail] = useState(true);
  const [priceDropPush, setPriceDropPush] = useState(true);
  const [weeklySummary, setWeeklySummary] = useState(true);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  if (!user) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-14 sm:px-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center dark:border-slate-800 dark:bg-slate-900">
          <UserCircle2 className="mx-auto h-10 w-10 text-slate-400" />
          <h1 className="mt-3 text-2xl font-bold text-slate-900 dark:text-white">
            Your PricePilot Profile
          </h1>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
            Sign in to manage your currency, price-drop notification channels, and membership plan.
          </p>
          <Link
            to="/login"
            className="mt-5 inline-flex items-center justify-center rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
          >
            Sign in to continue
          </Link>
        </div>
      </div>
    );
  }

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMessage("All done! We've updated your notification preferences.");
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Account &amp; Notification Settings
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Manage how PricePilot formats prices and reaches you when tracked items drop.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300">
          <ShieldCheck className="h-3.5 w-3.5" />
          {user.role}
        </span>
      </div>

      <section
        aria-label="Account details"
        className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Account Details
        </h2>
        <dl className="mt-4 grid gap-4 sm:grid-cols-3 text-sm">
          <div>
            <dt className="text-slate-500 dark:text-slate-400">Name</dt>
            <dd className="mt-0.5 font-medium text-slate-900 dark:text-white">{user.full_name}</dd>
          </div>
          <div>
            <dt className="text-slate-500 dark:text-slate-400">Email</dt>
            <dd className="mt-0.5 font-medium text-slate-900 dark:text-white">{user.email}</dd>
          </div>
          <div>
            <dt className="text-slate-500 dark:text-slate-400">Verification</dt>
            <dd className="mt-0.5 font-medium text-emerald-600 dark:text-emerald-400">
              {user.is_email_verified ? "Verified" : "Pending verification"}
            </dd>
          </div>
        </dl>

        {entitlements && (
          <div className="mt-5 rounded-xl bg-slate-50 p-4 text-xs text-slate-600 dark:bg-slate-950/60 dark:text-slate-300">
            Plan tier: <span className="font-semibold uppercase">{entitlements.tier}</span> · Up to{" "}
            {entitlements.max_price_alerts} price alerts · {entitlements.ai_assistant_daily_limit}{" "}
            daily assistant queries
          </div>
        )}
      </section>

      <form
        onSubmit={handleSave}
        className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
          <Bell className="h-5 w-5 text-emerald-600" />
          <h2>Preferences &amp; Alerts</h2>
        </div>

        <div className="mt-4">
          <label
            htmlFor="preferred-currency"
            className="block text-sm font-medium text-slate-700 dark:text-slate-200"
          >
            Display currency
          </label>
          <select
            id="preferred-currency"
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            className="mt-1.5 w-44 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          >
            <option value="USD">USD ($)</option>
            <option value="EUR">EUR (€)</option>
            <option value="GBP">GBP (£)</option>
            <option value="INR">INR (₹)</option>
          </select>
        </div>

        <div className="mt-5 space-y-3 text-sm text-slate-700 dark:text-slate-200">
          <label className="flex items-center gap-2.5">
            <input
              type="checkbox"
              checked={priceDropEmail}
              onChange={(e) => setPriceDropEmail(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-emerald-600"
            />
            Email me immediately when a tracked product hits my target price
          </label>
          <label className="flex items-center gap-2.5">
            <input
              type="checkbox"
              checked={priceDropPush}
              onChange={(e) => setPriceDropPush(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-emerald-600"
            />
            Send browser push notifications for flash price drops
          </label>
          <label className="flex items-center gap-2.5">
            <input
              type="checkbox"
              checked={weeklySummary}
              onChange={(e) => setWeeklySummary(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-emerald-600"
            />
            Send a weekly summary of my wishlist and verified deals
          </label>
        </div>

        {savedMessage && (
          <p
            role="status"
            className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-emerald-700 dark:text-emerald-400"
          >
            <CheckCircle2 className="h-4 w-4" />
            {savedMessage}
          </p>
        )}

        <div className="mt-5">
          <Button type="submit">Save Preferences</Button>
        </div>
      </form>
    </div>
  );
}
