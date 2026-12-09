import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, BellPlus, ExternalLink, Heart, ShieldCheck } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { PriceHistoryChart } from "@/components/catalog/PriceHistoryChart";
import { ProductCard } from "@/components/catalog/ProductCard";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui";
import { catalogService } from "@/services/catalogService";
import { intelligenceService } from "@/services/intelligenceService";
import { trackingService } from "@/services/trackingService";
import { useAuthStore } from "@/stores/authStore";

export function ProductDetailPage() {
  const { slug = "" } = useParams();
  const user = useAuthStore((s) => s.user);
  const [targetPrice, setTargetPrice] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  const { data: product, isLoading, isError } = useQuery({
    queryKey: ["catalog", "product", slug],
    queryFn: () => catalogService.getProductDetail(slug),
    enabled: Boolean(slug),
  });

  const { data: forecast } = useQuery({
    queryKey: ["intelligence", "forecast", slug],
    queryFn: () => intelligenceService.getProductForecast(slug, 14),
    enabled: Boolean(slug),
  });

  const { data: insights } = useQuery({
    queryKey: ["product-intelligence", "insights", slug],
    queryFn: () => intelligenceService.getProductInsights(slug),
    enabled: Boolean(slug),
  });

  const { data: advancedForecast } = useQuery({
    queryKey: ["forecasting", "predict", slug],
    queryFn: () => intelligenceService.getAdvancedForecast(slug, 14),
    enabled: Boolean(slug),
  });

  const wishlistMutation = useMutation({
    mutationFn: (variantId: string) => trackingService.addWishlistItem(variantId),
    onSuccess: () => setFeedback("Saved to your wishlist."),
  });

  const alertMutation = useMutation({
    mutationFn: ({ variantId, price }: { variantId: string; price: string }) =>
      trackingService.createAlert({ variant_id: variantId, target_price: price }),
    onSuccess: () => {
      setTargetPrice("");
      setFeedback("All done! We've set your price alert.");
    },
  });

  if (isLoading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-12 text-sm text-slate-500">
        Loading product details and store offers...
      </div>
    );
  }

  if (isError || !product) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Product not found</h1>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          We couldn&apos;t find that product in our catalog.
        </p>
        <Link to="/explore" className="mt-6 inline-block">
          <Button>Back to catalog</Button>
        </Link>
      </div>
    );
  }

  const primaryVariant = product.variants[0];

  function handleAlertSubmit(event: FormEvent) {
    event.preventDefault();
    if (!primaryVariant || !targetPrice.trim()) return;
    alertMutation.mutate({ variantId: primaryVariant.id, price: targetPrice.trim() });
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <Link
        to="/explore"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-emerald-600 hover:underline"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to explore
      </Link>

      <div className="mt-4 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            {product.brand ? <Badge variant="neutral">{product.brand.name}</Badge> : null}
            {product.category ? <Badge variant="info">{product.category.name}</Badge> : null}
            {product.is_simulated ? <Badge variant="warning">Simulated Dev Data</Badge> : null}
          </div>
          <h1 className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">
            {product.title}
          </h1>
        </div>

        <div className="flex gap-4">
          <Card>
            <CardContent className="px-4 py-3">
              <p className="text-xs text-slate-500 dark:text-slate-400">Best current total</p>
              <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                {product.lowest_current_price ? `$${product.lowest_current_price}` : "—"}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="px-4 py-3">
              <p className="text-xs text-slate-500 dark:text-slate-400">Historical low</p>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                {product.historical_lowest_price ? `$${product.historical_lowest_price}` : "—"}
              </p>
            </CardContent>
          </Card>
        </div>
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Store offers (sorted by total landed cost)</CardTitle>
          </CardHeader>
          <CardContent>
            {!primaryVariant || primaryVariant.offers.length === 0 ? (
              <p className="text-sm text-slate-500">No active store offers recorded yet.</p>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-slate-800">
                {primaryVariant.offers.map((offer) => (
                  <div
                    key={offer.mapping_id}
                    className="flex flex-wrap items-center justify-between gap-4 py-4 first:pt-0 last:pb-0"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-slate-900 dark:text-white">
                          {offer.store_name}
                        </span>
                        {offer.seller_is_official ? (
                          <Badge variant="success">
                            <ShieldCheck className="mr-1 h-3 w-3" />
                            Official
                          </Badge>
                        ) : null}
                      </div>
                      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                        {offer.stock_label ?? (offer.in_stock ? "In stock" : "Out of stock")} ·
                        Shipping: {Number(offer.shipping_cost) === 0 ? "Free" : `$${offer.shipping_cost}`}
                      </p>
                    </div>

                    <div className="flex items-center gap-4">
                      <div className="text-right">
                        <p className="text-lg font-bold text-slate-900 dark:text-white">
                          ${offer.total_price}
                        </p>
                        {offer.discount_percent ? (
                          <p className="text-xs font-medium text-emerald-600">
                            Save {offer.discount_percent}%
                          </p>
                        ) : null}
                      </div>
                      <a href={offer.product_url} target="_blank" rel="noreferrer">
                        <Button size="sm" variant="secondary">
                          Visit store
                          <ExternalLink className="h-3.5 w-3.5" />
                        </Button>
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Key specifications</CardTitle>
          </CardHeader>
          <CardContent>
            <dl className="divide-y divide-slate-100 text-sm dark:divide-slate-800">
              {Object.entries(product.specs).map(([key, val]) => (
                <div key={key} className="flex justify-between gap-4 py-2.5">
                  <dt className="font-medium text-slate-500 capitalize dark:text-slate-400">
                    {key.replaceAll("_", " ")}
                  </dt>
                  <dd className="text-right font-medium text-slate-900 dark:text-white">
                    {String(val)}
                  </dd>
                </div>
              ))}
            </dl>
          </CardContent>
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader>
          <CardTitle>Track this product</CardTitle>
        </CardHeader>
        <CardContent>
          {!user ? (
            <p className="text-sm text-slate-600 dark:text-slate-300">
              <Link to="/login" className="font-medium text-emerald-600 hover:underline">
                Sign in
              </Link>{" "}
              to save this product to your wishlist or set a target-price alert.
            </p>
          ) : !primaryVariant ? (
            <p className="text-sm text-slate-500">No trackable variant available yet.</p>
          ) : (
            <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
              <form onSubmit={handleAlertSubmit} className="flex flex-1 flex-wrap items-end gap-3">
                <div className="w-48">
                  <Input
                    label="Target price ($)"
                    type="number"
                    step="0.01"
                    min="1"
                    required
                    value={targetPrice}
                    onChange={(e) => setTargetPrice(e.target.value)}
                    placeholder={product.lowest_current_price ?? "299.00"}
                  />
                </div>
                <Button type="submit" isLoading={alertMutation.isPending}>
                  <BellPlus className="h-4 w-4" />
                  Set price alert
                </Button>
              </form>
              <Button
                variant="secondary"
                isLoading={wishlistMutation.isPending}
                onClick={() => wishlistMutation.mutate(primaryVariant.id)}
              >
                <Heart className="h-4 w-4" />
                Save to wishlist
              </Button>
            </div>
          )}
          {feedback ? (
            <p className="mt-3 text-sm font-medium text-emerald-600 dark:text-emerald-400">
              {feedback}
            </p>
          ) : null}
        </CardContent>
      </Card>

      {forecast ? (
        <Card className="mt-6">
          <CardHeader className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle>AI Price Forecast &amp; Deal Check ({forecast.horizon_days}-day)</CardTitle>
            <Badge
              variant={
                forecast.recommendation_action === "buy_now"
                  ? "success"
                  : forecast.recommendation_action === "wait"
                    ? "warning"
                    : "neutral"
              }
            >
              {forecast.recommendation_action === "buy_now"
                ? "Good time to buy"
                : forecast.recommendation_action === "wait"
                  ? "Consider waiting"
                  : "Steady pricing"}
            </Badge>
          </CardHeader>
          <CardContent className="grid gap-6 md:grid-cols-3">
            <div>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Predicted price ({forecast.horizon_days} days)
              </p>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                ${forecast.predicted_price}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Expected range: ${forecast.lower_bound} – ${forecast.upper_bound} (
                {Math.round(forecast.confidence_score * 100)}% confidence)
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500 dark:text-slate-400">Genuine deal score</p>
              <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                {forecast.discount_assessment.genuine_score}/100
              </p>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                {forecast.discount_assessment.verdict}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500 dark:text-slate-400">Purchase timing advice</p>
              <p className="mt-1 text-sm text-slate-700 dark:text-slate-200">
                {forecast.explanation}
              </p>
              {advancedForecast ? (
                <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                  Ensemble model: {advancedForecast.algorithm} ({advancedForecast.data_quality.clean_count} days analyzed,{" "}
                  {Math.round(advancedForecast.seasonal_strength * 100)}% seasonality)
                </p>
              ) : null}
            </div>
          </CardContent>
        </Card>
      ) : null}

      {insights ? (
        <Card className="mt-6">
          <CardHeader className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle>Value Score &amp; Price Trend</CardTitle>
            {insights.value_score ? (
              <Badge variant={insights.value_score.overall_score >= 65 ? "success" : "neutral"}>
                Value {insights.value_score.overall_score}/100 ({insights.value_score.tier})
              </Badge>
            ) : null}
          </CardHeader>
          <CardContent className="grid gap-6 md:grid-cols-3">
            <div>
              <p className="text-xs text-slate-500 dark:text-slate-400">Trend direction</p>
              <p className="text-lg font-semibold capitalize text-slate-900 dark:text-white">
                {insights.trend.direction.replaceAll("_", " ")}
              </p>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                {insights.trend.summary}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500 dark:text-slate-400">Moving averages</p>
              <p className="mt-1 text-sm text-slate-800 dark:text-slate-200">
                7d: {insights.trend.ma_7d ? `$${insights.trend.ma_7d}` : "—"} · 30d:{" "}
                {insights.trend.ma_30d ? `$${insights.trend.ma_30d}` : "—"}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Volatility: {insights.trend.volatility_percent}%
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500 dark:text-slate-400">Value assessment</p>
              <p className="mt-1 text-sm text-slate-700 dark:text-slate-200">
                {insights.value_score?.explanation ??
                  "Value scoring requires an active in-stock offer."}
              </p>
            </div>
          </CardContent>
        </Card>
      ) : null}

      <Card className="mt-6">
        <CardHeader>
          <CardTitle>Price history</CardTitle>
        </CardHeader>
        <CardContent>
          <PriceHistoryChart points={product.price_history} />
        </CardContent>
      </Card>

      {product.similar_products.length > 0 ? (
        <section className="mt-10">
          <h2 className="mb-4 text-xl font-bold text-slate-900 dark:text-white">
            Similar products
          </h2>
          <div className="grid gap-6 md:grid-cols-3">
            {product.similar_products.map((sim) => (
              <ProductCard key={sim.id} product={sim} />
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
