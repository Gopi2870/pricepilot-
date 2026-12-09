import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, CardContent } from "@/components/ui";
import { intelligenceService } from "@/services/intelligenceService";

export function DealsPage() {
  const { data: deals = [], isLoading, isError } = useQuery({
    queryKey: ["intelligence", "deals"],
    queryFn: () => intelligenceService.listVerifiedDeals(),
  });

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Verified Deals</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
          Every discount is checked against historical prices so inflated list prices don&apos;t
          slip through.
        </p>
      </div>

      <div className="mt-8 space-y-4">
        {isLoading ? (
          <p className="text-sm text-slate-500">Checking historical prices across deals...</p>
        ) : isError ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-rose-600">
              We couldn&apos;t load verified deals right now.
            </CardContent>
          </Card>
        ) : deals.length === 0 ? (
          <Card>
            <CardContent className="py-10 text-center">
              <p className="text-base font-medium text-slate-800 dark:text-slate-100">
                No deals to evaluate yet.
              </p>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Visit Explore to sync the simulated catalog first.
              </p>
              <Link to="/explore" className="mt-4 inline-block">
                <Button>Go to Explore</Button>
              </Link>
            </CardContent>
          </Card>
        ) : (
          deals.map((deal) => (
            <Card key={deal.product_id}>
              <CardContent className="flex flex-wrap items-center justify-between gap-4">
                <div className="max-w-2xl">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={deal.is_genuine_deal ? "success" : "neutral"}>
                      {deal.is_genuine_deal ? (
                        <CheckCircle2 className="mr-1 h-3 w-3" />
                      ) : (
                        <Sparkles className="mr-1 h-3 w-3" />
                      )}
                      Deal score: {deal.genuine_score}/100
                    </Badge>
                    {deal.suspicious_list_inflation ? (
                      <Badge variant="warning">
                        <AlertTriangle className="mr-1 h-3 w-3" />
                        Inflated list price
                      </Badge>
                    ) : null}
                    {deal.is_simulated ? <Badge variant="neutral">Simulated</Badge> : null}
                  </div>
                  <Link
                    to={`/products/${deal.product_slug}`}
                    className="mt-2 block text-lg font-semibold text-slate-900 hover:text-emerald-600 dark:text-white"
                  >
                    {deal.product_title}
                  </Link>
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{deal.verdict}</p>
                </div>

                <div className="flex items-center gap-5">
                  <div className="text-right">
                    <p className="text-2xl font-bold text-slate-900 dark:text-white">
                      ${deal.current_best_price}
                    </p>
                    {deal.original_price ? (
                      <p className="text-xs text-slate-400 line-through">${deal.original_price}</p>
                    ) : null}
                  </div>
                  <Link to={`/products/${deal.product_slug}`}>
                    <Button variant="secondary" size="sm">
                      Inspect history
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
