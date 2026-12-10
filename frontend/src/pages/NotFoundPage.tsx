import { Link } from "react-router-dom";
import { Compass } from "lucide-react";

export function NotFoundPage() {
  return (
    <main className="mx-auto max-w-2xl px-4 py-16 text-center sm:px-6">
      <Compass className="mx-auto h-12 w-12 text-emerald-600" aria-hidden="true" />
      <h1 className="mt-4 text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
        We couldn&apos;t find that page
      </h1>
      <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
        The link may have moved or been mistyped. Jump back to product discovery or check your
        tracked alerts.
      </p>
      <div className="mt-6 flex flex-wrap justify-center gap-3">
        <Link
          to="/explore"
          className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
        >
          Browse Products
        </Link>
        <Link
          to="/"
          className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          Return Home
        </Link>
      </div>
    </main>
  );
}
