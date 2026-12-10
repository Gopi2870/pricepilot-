import { TrendingDown, TrendingUp, Minus } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PriceForecast } from "@/types/intelligence";

interface PriceForecastPanelProps {
  forecast: PriceForecast | null | undefined;
  horizonDays: number;
  onHorizonChange?: (days: number) => void;
  isLoading?: boolean;
}

const ACTION_META: Record<
  string,
  { label: string; tone: string; Icon: typeof TrendingDown }
> = {
  buy_now: {
    label: "Good time to buy",
    tone: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300",
    Icon: TrendingUp,
  },
  wait: {
    label: "Consider waiting",
    tone: "bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300",
    Icon: TrendingDown,
  },
  neutral: {
    label: "Price looks steady",
    tone: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200",
    Icon: Minus,
  },
};

export function PriceForecastPanel({
  forecast,
  horizonDays,
  onHorizonChange,
  isLoading = false,
}: PriceForecastPanelProps) {
  if (isLoading) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Calculating price outlook...
        </p>
      </div>
    );
  }

  if (!forecast) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <h3 className="text-base font-semibold text-slate-900 dark:text-white">
          AI Price Outlook
        </h3>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          We haven&apos;t collected enough price history for this product yet.
        </p>
      </div>
    );
  }

  const currentVal = Number(forecast.current_best_price ?? forecast.predicted_price);
  const predictedVal = Number(forecast.predicted_price);
  const lowerVal = Number(forecast.lower_bound);
  const upperVal = Number(forecast.upper_bound);
  const midpointVal = Number(((currentVal + predictedVal) / 2).toFixed(2));

  const chartData = [
    {
      label: "Today",
      expected: currentVal,
      low: currentVal,
      high: currentVal,
    },
    {
      label: `Day ${Math.max(1, Math.round(horizonDays / 2))}`,
      expected: midpointVal,
      low: Number(((currentVal + lowerVal) / 2).toFixed(2)),
      high: Number(((currentVal + upperVal) / 2).toFixed(2)),
    },
    {
      label: `Day ${horizonDays}`,
      expected: predictedVal,
      low: lowerVal,
      high: upperVal,
    },
  ];

  const meta = ACTION_META[forecast.recommendation_action] ?? ACTION_META.neutral;
  const BadgeIcon = meta.Icon;

  return (
    <section
      aria-label="AI Price Outlook"
      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">
            AI Price Outlook ({horizonDays}-Day Window)
          </h3>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            {forecast.explanation}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${meta.tone}`}
          >
            <BadgeIcon className="h-3.5 w-3.5" />
            {meta.label}
          </span>
          {onHorizonChange && (
            <select
              aria-label="Forecast horizon"
              value={horizonDays}
              onChange={(e) => onHorizonChange(Number(e.target.value))}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            >
              <option value={7}>7 days</option>
              <option value={14}>14 days</option>
              <option value={30}>30 days</option>
            </select>
          )}
        </div>
      </div>

      <div className="mt-5 grid grid-cols-3 gap-4 rounded-xl bg-slate-50 p-4 dark:bg-slate-950/60">
        <div>
          <span className="text-xs text-slate-500 dark:text-slate-400">Expected price</span>
          <p className="mt-0.5 text-lg font-bold text-slate-900 dark:text-white">
            ${predictedVal.toFixed(2)}
          </p>
        </div>
        <div>
          <span className="text-xs text-slate-500 dark:text-slate-400">Confidence range</span>
          <p className="mt-0.5 text-sm font-semibold text-slate-800 dark:text-slate-200">
            ${lowerVal.toFixed(2)} – ${upperVal.toFixed(2)}
          </p>
        </div>
        <div>
          <span className="text-xs text-slate-500 dark:text-slate-400">Model confidence</span>
          <p className="mt-0.5 text-sm font-semibold text-emerald-600 dark:text-emerald-400">
            {Math.round(forecast.confidence_score * 100)}% ({forecast.algorithm})
          </p>
        </div>
      </div>

      <div className="mt-5 h-52 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
            <XAxis dataKey="label" tick={{ fontSize: 12 }} />
            <YAxis tick={{ fontSize: 12 }} domain={["auto", "auto"]} />
            <Tooltip />
            <Area
              type="monotone"
              dataKey="high"
              stroke="#94a3b8"
              fill="#cbd5e1"
              fillOpacity={0.25}
              name="Upper bound"
            />
            <Area
              type="monotone"
              dataKey="expected"
              stroke="#10b981"
              fill="#10b981"
              fillOpacity={0.2}
              name="Expected"
            />
            <Area
              type="monotone"
              dataKey="low"
              stroke="#94a3b8"
              fill="#ffffff"
              fillOpacity={0.1}
              name="Lower bound"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
