import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";

const queryClient = new QueryClient();

function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col justify-center px-6 py-16">
      <div className="mb-4 inline-flex w-fit items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 dark:border-emerald-900/60 dark:bg-emerald-950/50 dark:text-emerald-300">
        PricePilot Preview
      </div>
      <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl dark:text-white">
        Find the right product without spending hours comparing prices.
      </h1>
      <p className="mt-4 max-w-2xl text-lg text-slate-600 dark:text-slate-300">
        Compare real-time offers across trusted retailers, verify whether a sale price is genuinely
        low, and get notified the moment a product hits your target budget.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Link
          to="/explore"
          className="rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-slate-800 dark:bg-emerald-500 dark:text-slate-950 dark:hover:bg-emerald-400"
        >
          Browse products
        </Link>
        <Link
          to="/alerts"
          className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          Manage price alerts
        </Link>
      </div>
    </main>
  );
}

function PlaceholderSection({ title, description }: { title: string; description: string }) {
  return (
    <main className="mx-auto max-w-4xl px-6 py-16">
      <Link to="/" className="text-sm font-medium text-emerald-600 hover:underline">
        ← Back to home
      </Link>
      <h1 className="mt-4 text-3xl font-bold text-slate-900 dark:text-white">{title}</h1>
      <p className="mt-2 text-slate-600 dark:text-slate-300">{description}</p>
    </main>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route
            path="/explore"
            element={
              <PlaceholderSection
                title="Product Discovery"
                description="Search, category browsing, and multi-store comparison are being built in Phase 4."
              />
            }
          />
          <Route
            path="/alerts"
            element={
              <PlaceholderSection
                title="Price Alerts"
                description="Target-price tracking and alert notifications are being built in Phase 5."
              />
            }
          />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
