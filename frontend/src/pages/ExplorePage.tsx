import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Scale, Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ProductCard } from "@/components/catalog/ProductCard";
import { Button, Card, CardContent } from "@/components/ui";
import { catalogService } from "@/services/catalogService";

export function ExplorePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [queryInput, setQueryInput] = useState(searchParams.get("q") ?? "");
  const [compareSlugs, setCompareSlugs] = useState<string[]>([]);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const q = searchParams.get("q") ?? undefined;
  const category = searchParams.get("category") ?? undefined;
  const brand = searchParams.get("brand") ?? undefined;
  const sortBy = (searchParams.get("sort_by") as
    | "relevance"
    | "price_asc"
    | "price_desc"
    | "discount"
    | null) ?? "relevance";

  const { data, isLoading, isError } = useQuery({
    queryKey: ["catalog", "products", q, category, brand, sortBy],
    queryFn: () => catalogService.searchProducts({ q, category, brand, sort_by: sortBy }),
  });

  const syncMutation = useMutation({
    mutationFn: () => catalogService.syncSimulatedCatalog(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["catalog"] });
    },
  });

  function updateFilter(key: string, value: string | undefined) {
    const next = new URLSearchParams(searchParams);
    if (value) {
      next.set(key, value);
    } else {
      next.delete(key);
    }
    setSearchParams(next);
  }

  function handleSearchSubmit(event: FormEvent) {
    event.preventDefault();
    updateFilter("q", queryInput.trim() || undefined);
  }

  function toggleCompare(slug: string) {
    setCompareSlugs((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug].slice(0, 4)
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Explore products</h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Compare prices across retailers and inspect historical trends before you buy.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {compareSlugs.length >= 2 ? (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate(`/compare?slugs=${compareSlugs.join(",")}`)}
            >
              <Scale className="h-4 w-4" />
              Compare ({compareSlugs.length})
            </Button>
          ) : null}
          <Button
            variant="ghost"
            size="sm"
            isLoading={syncMutation.isPending}
            onClick={() => syncMutation.mutate()}
          >
            <RefreshCw className="h-4 w-4" />
            Sync dev catalog
          </Button>
        </div>
      </div>

      <form onSubmit={handleSearchSubmit} className="mt-6 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={queryInput}
            onChange={(e) => setQueryInput(e.target.value)}
            placeholder="Search by product name or model..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2.5 pr-4 pl-10 text-sm text-slate-900 focus:border-emerald-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
          />
        </div>
        <select
          aria-label="Sort products"
          value={sortBy}
          onChange={(e) => updateFilter("sort_by", e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
        >
          <option value="relevance">Sort: Relevance</option>
          <option value="price_asc">Price: Low to High</option>
          <option value="price_desc">Price: High to Low</option>
          <option value="discount">Biggest Discount</option>
        </select>
        <Button type="submit">Search</Button>
      </form>

      {data && (data.categories.length > 0 || data.brands.length > 0) ? (
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => {
              const next = new URLSearchParams(searchParams);
              next.delete("category");
              next.delete("brand");
              setSearchParams(next);
            }}
            className={`rounded-full border px-3 py-1 text-xs font-medium ${
              !category && !brand
                ? "border-emerald-600 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                : "border-slate-200 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
            }`}
          >
            All
          </button>
          {data.categories.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => updateFilter("category", category === cat.slug ? undefined : cat.slug)}
              className={`rounded-full border px-3 py-1 text-xs font-medium ${
                category === cat.slug
                  ? "border-emerald-600 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                  : "border-slate-200 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
              }`}
            >
              {cat.name}
            </button>
          ))}
          {data.brands.map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => updateFilter("brand", brand === b.slug ? undefined : b.slug)}
              className={`rounded-full border px-3 py-1 text-xs font-medium ${
                brand === b.slug
                  ? "border-sky-600 bg-sky-50 text-sky-700 dark:bg-sky-950/60 dark:text-sky-300"
                  : "border-slate-200 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
              }`}
            >
              {b.name}
            </button>
          ))}
        </div>
      ) : null}

      <div className="mt-8">
        {isLoading ? (
          <div className="grid gap-6 md:grid-cols-3">
            {[1, 2, 3].map((idx) => (
              <Card key={idx} className="h-56 animate-pulse bg-slate-100 dark:bg-slate-900">
                <CardContent>{null}</CardContent>
              </Card>
            ))}
          </div>
        ) : isError ? (
          <Card>
            <CardContent className="py-12 text-center text-sm text-rose-600">
              We couldn&apos;t load the product catalog right now. Make sure the backend API is
              running and try again.
            </CardContent>
          </Card>
        ) : data && data.items.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center">
              <p className="text-base font-medium text-slate-800 dark:text-slate-100">
                No matching products found yet.
              </p>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Try clearing your filters or sync the simulated development catalog to explore sample
                offers.
              </p>
              <Button
                className="mt-4"
                isLoading={syncMutation.isPending}
                onClick={() => syncMutation.mutate()}
              >
                Load simulated catalog
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {data?.items.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
                isSelectedForCompare={compareSlugs.includes(product.slug)}
                onToggleCompare={toggleCompare}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
