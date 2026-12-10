import { CheckCircle2, ExternalLink, ShieldCheck } from "lucide-react";

export interface StoreOfferRow {
  storeName: string;
  sellerName?: string | null;
  basePrice: number;
  shippingCost: number;
  inStock: boolean;
  valueScore?: number;
  trustScore?: number;
  offerUrl?: string | null;
  isSimulated?: boolean;
}

interface ComparisonMatrixTableProps {
  offers: StoreOfferRow[];
  currencySymbol?: string;
}

export function ComparisonMatrixTable({
  offers,
  currencySymbol = "$",
}: ComparisonMatrixTableProps) {
  if (offers.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
        We don&apos;t have store offers to compare for this product yet.
      </div>
    );
  }

  const sorted = [...offers].sort(
    (a, b) => a.basePrice + a.shippingCost - (b.basePrice + b.shippingCost)
  );
  const lowestLanded = sorted[0].basePrice + sorted[0].shippingCost;

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="border-b border-slate-100 px-5 py-4 dark:border-slate-800">
        <h3 className="text-base font-semibold text-slate-900 dark:text-white">
          Store &amp; Landed-Cost Comparison
        </h3>
        <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
          Sorted by total checkout cost including shipping.
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950 dark:text-slate-400">
            <tr>
              <th className="px-5 py-3">Store &amp; Seller</th>
              <th className="px-5 py-3">Item Price</th>
              <th className="px-5 py-3">Shipping</th>
              <th className="px-5 py-3">Landed Total</th>
              <th className="px-5 py-3">Availability</th>
              <th className="px-5 py-3">Value</th>
              <th className="px-5 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {sorted.map((offer, idx) => {
              const landed = offer.basePrice + offer.shippingCost;
              const isBest = idx === 0 && Math.abs(landed - lowestLanded) < 0.01;
              return (
                <tr
                  key={`${offer.storeName}-${offer.sellerName ?? idx}`}
                  className={isBest ? "bg-emerald-50/40 dark:bg-emerald-950/20" : undefined}
                >
                  <td className="px-5 py-3.5">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-900 dark:text-white">
                        {offer.storeName}
                      </span>
                      {isBest && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300">
                          <CheckCircle2 className="h-3 w-3" />
                          Best Value
                        </span>
                      )}
                      {offer.isSimulated && (
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                          Simulated
                        </span>
                      )}
                    </div>
                    {offer.sellerName && (
                      <p className="mt-0.5 flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400">
                        <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                        {offer.sellerName}
                        {typeof offer.trustScore === "number"
                          ? ` (${Math.round(offer.trustScore * 100)}% trust)`
                          : ""}
                      </p>
                    )}
                  </td>
                  <td className="px-5 py-3.5 text-slate-700 dark:text-slate-200">
                    {currencySymbol}
                    {offer.basePrice.toFixed(2)}
                  </td>
                  <td className="px-5 py-3.5 text-slate-600 dark:text-slate-300">
                    {offer.shippingCost === 0
                      ? "Free shipping"
                      : `${currencySymbol}${offer.shippingCost.toFixed(2)}`}
                  </td>
                  <td className="px-5 py-3.5 font-bold text-slate-900 dark:text-white">
                    {currencySymbol}
                    {landed.toFixed(2)}
                  </td>
                  <td className="px-5 py-3.5">
                    <span
                      className={
                        offer.inStock
                          ? "text-xs font-medium text-emerald-700 dark:text-emerald-400"
                          : "text-xs font-medium text-rose-600 dark:text-rose-400"
                      }
                    >
                      {offer.inStock ? "In stock" : "Out of stock"}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-slate-700 dark:text-slate-200">
                    {typeof offer.valueScore === "number"
                      ? `${Math.round(offer.valueScore)}/100`
                      : "—"}
                  </td>
                  <td className="px-5 py-3.5 text-right">
                    {offer.offerUrl ? (
                      <a
                        href={offer.offerUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-medium text-emerald-600 hover:underline dark:text-emerald-400"
                      >
                        Visit store
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    ) : (
                      <span className="text-xs text-slate-400">Unavailable</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
