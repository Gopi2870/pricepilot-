import { useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles, ThumbsDown, ThumbsUp, Wallet } from "lucide-react";
import { Button } from "@/components/ui/Button";
import {
  useBudgetOptimizer,
  useRecommendationFeedback,
  useRecommendationsFeed,
} from "@/hooks/usePlatformIntelligence";

export function RecommendationsPage() {
  const [category, setCategory] = useState<string>("");
  const [budgetInput, setBudgetInput] = useState<string>("500");
  const { data, isLoading, isError } = useRecommendationsFeed(
    12,
    category.trim() || undefined
  );
  const optimizer = useBudgetOptimizer();
  const feedback = useRecommendationFeedback();

  const handleOptimize = (e: React.FormEvent) => {
    e.preventDefault();
    const numeric = Number(budgetInput);
    if (!Number.isFinite(numeric) || numeric <= 0) {
      return;
    }
    optimizer.mutate({
      budget: numeric,
      category: category.trim() || undefined,
      max_items: 5,
    });
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300">
            <Sparkles className="h-3.5 w-3.5" />
            Smart Picks
          </span>
          <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Personalized Recommendations
          </h1>
          <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">
            Find the right products without spending hours comparing specs and store listings.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="rec-category" className="sr-only">
            Filter by category
          </label>
          <select
            id="rec-category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
          >
            <option value="">All categories</option>
            <option value="audio">Audio</option>
            <option value="laptops">Laptops</option>
            <option value="monitors">Monitors</option>
            <option value="accessories">Accessories</option>
          </select>
        </div>
      </div>

      <section
        aria-label="Budget optimizer"
        className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
          <Wallet className="h-5 w-5 text-emerald-600" />
          <h2>Build a Bundle Within Your Budget</h2>
        </div>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
          Enter a target spend and we will select the highest-value combination that fits.
        </p>

        <form onSubmit={handleOptimize} className="mt-4 flex flex-wrap items-center gap-3">
          <label htmlFor="budget-input" className="text-sm font-medium text-slate-700 dark:text-slate-200">
            Budget (USD)
          </label>
          <input
            id="budget-input"
            type="number"
            min="10"
            step="10"
            value={budgetInput}
            onChange={(e) => setBudgetInput(e.target.value)}
            className="w-36 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          />
          <Button type="submit" isLoading={optimizer.isPending}>
            Optimize Bundle
          </Button>
        </form>

        {optimizer.data && (
          <div className="mt-5 rounded-xl bg-slate-50 p-4 dark:bg-slate-950/60">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <span className="font-medium text-slate-900 dark:text-white">
                Selected {optimizer.data.selected_items.length} item(s) for $
                {optimizer.data.total_cost.toFixed(2)}
              </span>
              <span className="text-emerald-700 dark:text-emerald-400">
                ${optimizer.data.remaining_budget.toFixed(2)} left under budget
              </span>
            </div>
            <ul className="mt-3 space-y-2">
              {optimizer.data.selected_items.map((item) => (
                <li
                  key={item.product_id}
                  className="flex items-center justify-between text-sm text-slate-700 dark:text-slate-200"
                >
                  <Link to={`/products/${item.slug}`} className="font-medium hover:underline">
                    {item.title}
                  </Link>
                  <span>${item.price.toFixed(2)}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      <section aria-label="Recommended products" className="mt-8">
        {isLoading && (
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Finding the best matches for you...
          </p>
        )}

        {isError && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/40 dark:text-amber-200">
            We could not load personalized picks right now. Please try again in a moment.
          </div>
        )}

        {!isLoading && !isError && (!data || data.items.length === 0) && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
            We haven&apos;t gathered enough browsing signals for personalized picks yet. Explore a
            few products or run the budget optimizer above to get started.
          </div>
        )}

        {data && data.items.length > 0 && (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((item) => (
              <article
                key={item.product_id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-xs font-medium uppercase tracking-wide text-emerald-600 dark:text-emerald-400">
                      {item.brand ?? item.category ?? "Top Match"}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      Match {Math.round(item.score * 100)}%
                    </span>
                  </div>
                  <Link
                    to={`/products/${item.slug}`}
                    className="mt-2 block text-base font-semibold text-slate-900 hover:text-emerald-600 dark:text-white"
                  >
                    {item.title}
                  </Link>
                  <p className="mt-1 text-lg font-bold text-slate-900 dark:text-white">
                    ${item.price.toFixed(2)}
                  </p>
                  <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                    {item.explanation}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
                  <Link
                    to={`/products/${item.slug}`}
                    className="text-xs font-medium text-emerald-600 hover:underline dark:text-emerald-400"
                  >
                    Compare stores →
                  </Link>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      aria-label={`Helpful recommendation for ${item.title}`}
                      onClick={() =>
                        feedback.mutate({ product_id: item.product_id, signal: "click" })
                      }
                      className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-emerald-600 dark:hover:bg-slate-800"
                    >
                      <ThumbsUp className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Dismiss recommendation for ${item.title}`}
                      onClick={() =>
                        feedback.mutate({ product_id: item.product_id, signal: "dismiss" })
                      }
                      className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-rose-600 dark:hover:bg-slate-800"
                    >
                      <ThumbsDown className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
