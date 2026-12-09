import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ExternalLink, ShieldCheck } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { PriceHistoryChart } from "@/components/catalog/PriceHistoryChart";
import { ProductCard } from "@/components/catalog/ProductCard";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { catalogService } from "@/services/catalogService";

export function ProductDetailPage() {
  const { slug = "" } = useParams();

  const { data: product, isLoading, isError } = useQuery({
    queryKey: ["catalog", "product", slug],
    queryFn: () => catalogService.getProductDetail(slug),
    enabled: Boolean(slug),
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
