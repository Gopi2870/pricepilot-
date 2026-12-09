import { ArrowUpRight, Scale } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, CardContent } from "@/components/ui";
import type { ProductSummary } from "@/types/catalog";

interface ProductCardProps {
  product: ProductSummary;
  isSelectedForCompare?: boolean;
  onToggleCompare?: (slug: string) => void;
}

export function ProductCard({
  product,
  isSelectedForCompare = false,
  onToggleCompare,
}: ProductCardProps) {
  return (
    <Card className="flex flex-col justify-between transition hover:border-emerald-300 dark:hover:border-emerald-700">
      <CardContent className="flex flex-1 flex-col justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-medium tracking-wide text-slate-500 uppercase dark:text-slate-400">
              {product.brand_name ?? "Generic"} · {product.category_name ?? "Catalog"}
            </span>
            <div className="flex items-center gap-1.5">
              {product.discount_percent ? (
                <Badge variant="success">{product.discount_percent}% off</Badge>
              ) : null}
              {product.is_simulated ? <Badge variant="neutral">Simulated</Badge> : null}
            </div>
          </div>

          <Link
            to={`/products/${product.slug}`}
            className="mt-2 block text-base font-semibold text-slate-900 hover:text-emerald-600 dark:text-white dark:hover:text-emerald-400"
          >
            {product.title}
          </Link>
        </div>

        <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
          <div className="flex items-baseline justify-between">
            <div>
              {product.lowest_price ? (
                <div className="flex items-baseline gap-2">
                  <span className="text-2xl font-bold text-slate-900 dark:text-white">
                    ${product.lowest_price}
                  </span>
                  {product.highest_original_price ? (
                    <span className="text-xs text-slate-400 line-through">
                      ${product.highest_original_price}
                    </span>
                  ) : null}
                </div>
              ) : (
                <span className="text-sm text-slate-500">Price unavailable</span>
              )}
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Across {product.store_count} {product.store_count === 1 ? "store" : "stores"}
              </p>
            </div>

            <Badge variant={product.in_stock ? "info" : "warning"}>
              {product.in_stock ? "In stock" : "Out of stock"}
            </Badge>
          </div>

          <div className="mt-4 flex items-center gap-2">
            <Link to={`/products/${product.slug}`} className="flex-1">
              <Button variant="primary" size="sm" className="w-full">
                Compare offers
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
            {onToggleCompare ? (
              <Button
                variant={isSelectedForCompare ? "secondary" : "ghost"}
                size="sm"
                onClick={() => onToggleCompare(product.slug)}
                aria-pressed={isSelectedForCompare}
                aria-label={`Compare ${product.title}`}
              >
                <Scale className="h-3.5 w-3.5" />
              </Button>
            ) : null}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
