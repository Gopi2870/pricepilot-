import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { Badge, Button, Card, CardContent } from "@/components/ui";
import { catalogService } from "@/services/catalogService";

export function ComparePage() {
  const [searchParams] = useSearchParams();
  const slugsParam = searchParams.get("slugs") ?? "";
  const slugs = slugsParam
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  const { data, isLoading } = useQuery({
    queryKey: ["catalog", "compare", slugs],
    queryFn: () => catalogService.compareProducts(slugs),
    enabled: slugs.length > 0,
  });

  if (slugs.length === 0) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Compare products</h1>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          Select at least two products on the Explore page to compare specs and store prices side by
          side.
        </p>
        <Link to="/explore" className="mt-6 inline-block">
          <Button>Browse products</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Product comparison</h1>
      <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
        Side-by-side prices, historical lows, and technical specifications.
      </p>

      {isLoading ? (
        <p className="mt-8 text-sm text-slate-500">Loading comparison...</p>
      ) : (
        <div className="mt-6 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {data?.products.map((item) => (
            <Card key={item.id}>
              <CardContent className="space-y-4">
                <div>
                  <Badge variant="neutral">{item.brand?.name ?? "Catalog"}</Badge>
                  <Link
                    to={`/products/${item.slug}`}
                    className="mt-2 block text-lg font-semibold text-slate-900 hover:text-emerald-600 dark:text-white"
                  >
                    {item.title}
                  </Link>
                </div>

                <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
                  <div>
                    <p className="text-xs text-slate-500">Best price</p>
                    <p className="text-lg font-bold text-emerald-600">
                      ${item.lowest_current_price ?? "—"}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-500">Historical low</p>
                    <p className="text-lg font-bold text-slate-900 dark:text-white">
                      ${item.historical_lowest_price ?? "—"}
                    </p>
                  </div>
                </div>

                <dl className="divide-y divide-slate-100 text-xs dark:divide-slate-800">
                  {Object.entries(item.specs).map(([k, v]) => (
                    <div key={k} className="flex justify-between py-2">
                      <dt className="text-slate-500 capitalize">{k.replaceAll("_", " ")}</dt>
                      <dd className="font-medium text-slate-900 dark:text-white">{String(v)}</dd>
                    </div>
                  ))}
                </dl>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
