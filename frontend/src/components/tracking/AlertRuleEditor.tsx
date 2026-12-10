import { useState } from "react";
import { BellRing } from "lucide-react";
import { Button } from "@/components/ui/Button";

export interface AlertRuleDraft {
  targetPrice: number;
  notifyEmail: boolean;
  notifyPush: boolean;
}

interface AlertRuleEditorProps {
  productTitle: string;
  currentPrice: number;
  historicalLowPrice?: number | null;
  onSave: (draft: AlertRuleDraft) => void;
  isSaving?: boolean;
}

export function AlertRuleEditor({
  productTitle,
  currentPrice,
  historicalLowPrice,
  onSave,
  isSaving = false,
}: AlertRuleEditorProps) {
  const defaultTarget = Number((currentPrice * 0.9).toFixed(2));
  const [targetInput, setTargetInput] = useState<string>(String(defaultTarget));
  const [notifyEmail, setNotifyEmail] = useState(true);
  const [notifyPush, setNotifyPush] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const applyPreset = (price: number) => {
    setError(null);
    setTargetInput(price.toFixed(2));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const parsed = Number(targetInput);
    if (!Number.isFinite(parsed) || parsed <= 0) {
      setError("Please enter a target price greater than $0.");
      return;
    }
    if (!notifyEmail && !notifyPush) {
      setError("Choose at least one notification channel so we can reach you.");
      return;
    }
    setError(null);
    onSave({
      targetPrice: Number(parsed.toFixed(2)),
      notifyEmail,
      notifyPush,
    });
  };

  return (
    <form
      noValidate
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
        <BellRing className="h-5 w-5 text-emerald-600" />
        <h3>Set a Price-Drop Alert</h3>
      </div>
      <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
        We&apos;ll watch <span className="font-medium">{productTitle}</span> (currently $
        {currentPrice.toFixed(2)}) and notify you as soon as it reaches your target.
      </p>

      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => applyPreset(currentPrice * 0.9)}
          className="rounded-full border border-slate-200 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          10% off (${(currentPrice * 0.9).toFixed(2)})
        </button>
        <button
          type="button"
          onClick={() => applyPreset(currentPrice * 0.8)}
          className="rounded-full border border-slate-200 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          20% off (${(currentPrice * 0.8).toFixed(2)})
        </button>
        {typeof historicalLowPrice === "number" && historicalLowPrice > 0 && (
          <button
            type="button"
            onClick={() => applyPreset(historicalLowPrice)}
            className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-100 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-300"
          >
            Match historical low (${historicalLowPrice.toFixed(2)})
          </button>
        )}
      </div>

      <div className="mt-4">
        <label
          htmlFor="alert-target-price"
          className="block text-sm font-medium text-slate-700 dark:text-slate-200"
        >
          Target price (USD)
        </label>
        <input
          id="alert-target-price"
          type="number"
          step="0.01"
          min="0.01"
          value={targetInput}
          onChange={(e) => setTargetInput(e.target.value)}
          className="mt-1.5 w-44 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
        />
      </div>

      <div className="mt-4 flex flex-wrap gap-5 text-sm text-slate-700 dark:text-slate-200">
        <label className="inline-flex items-center gap-2">
          <input
            type="checkbox"
            checked={notifyEmail}
            onChange={(e) => setNotifyEmail(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-emerald-600"
          />
          Email alerts
        </label>
        <label className="inline-flex items-center gap-2">
          <input
            type="checkbox"
            checked={notifyPush}
            onChange={(e) => setNotifyPush(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-emerald-600"
          />
          Push notifications
        </label>
      </div>

      {error && (
        <p role="alert" className="mt-3 text-sm text-rose-600 dark:text-rose-400">
          {error}
        </p>
      )}

      <div className="mt-5">
        <Button type="submit" isLoading={isSaving}>
          Save Price Alert
        </Button>
      </div>
    </form>
  );
}
