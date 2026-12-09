import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Crown } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { commerceService } from "@/services/commerceService";
import { useAuthStore } from "@/stores/authStore";

export function PricingPage() {
  const user = useAuthStore((s) => s.user);
  const queryClient = useQueryClient();
  const [billingCycle, setBillingCycle] = useState<"monthly" | "yearly">("monthly");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const { data: plans = [] } = useQuery({
    queryKey: ["commerce", "plans"],
    queryFn: () => commerceService.listPlans(),
  });

  const { data: subscription } = useQuery({
    queryKey: ["commerce", "subscription"],
    queryFn: () => commerceService.getMySubscription(),
    enabled: Boolean(user),
  });

  const upgradeMutation = useMutation({
    mutationFn: () => commerceService.upgradeToPro(billingCycle),
    onSuccess: (res) => {
      setStatusMessage(res.message);
      queryClient.invalidateQueries({ queryKey: ["commerce", "subscription"] });
    },
  });

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
      <div className="text-center">
        <Badge variant="info">Simple membership</Badge>
        <h1 className="mt-3 text-3xl font-bold text-slate-900 sm:text-4xl dark:text-white">
          Start free, upgrade only if you want deeper alerts
        </h1>
        <p className="mt-2 text-base text-slate-600 dark:text-slate-300">
          Every shopper gets multi-store price comparison and 90-day history. Go Pro for unlimited
          alerts and 60-day AI forecasts.
        </p>

        <div className="mt-6 inline-flex rounded-lg border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900">
          <button
            type="button"
            onClick={() => setBillingCycle("monthly")}
            className={`rounded-md px-4 py-1.5 text-sm font-medium ${
              billingCycle === "monthly"
                ? "bg-emerald-600 text-white"
                : "text-slate-600 dark:text-slate-300"
            }`}
          >
            Monthly
          </button>
          <button
            type="button"
            onClick={() => setBillingCycle("yearly")}
            className={`rounded-md px-4 py-1.5 text-sm font-medium ${
              billingCycle === "yearly"
                ? "bg-emerald-600 text-white"
                : "text-slate-600 dark:text-slate-300"
            }`}
          >
            Yearly (Save 2 months)
          </button>
        </div>
      </div>

      {statusMessage ? (
        <div className="mt-6 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-center text-sm font-medium text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-200">
          {statusMessage}
        </div>
      ) : null}

      <div className="mt-10 grid gap-6 md:grid-cols-2">
        {plans.map((plan) => {
          const isPro = plan.tier === "premium";
          const isCurrent = subscription?.plan_tier === plan.tier;
          const displayPrice =
            isPro && billingCycle === "yearly" ? "90.00" : plan.monthly_price;
          const unit = isPro && billingCycle === "yearly" ? "/year" : "/month";

          return (
            <Card
              key={plan.tier}
              className={isPro ? "border-emerald-400 dark:border-emerald-700" : ""}
            >
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  {isPro ? <Crown className="h-4 w-4 text-amber-500" /> : null}
                  {plan.name}
                </CardTitle>
                {isCurrent ? <Badge variant="success">Current plan</Badge> : null}
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="flex items-baseline gap-1">
                  <span className="text-4xl font-bold text-slate-900 dark:text-white">
                    ${displayPrice}
                  </span>
                  <span className="text-sm text-slate-500">{unit}</span>
                </div>

                <ul className="space-y-2.5 text-sm text-slate-600 dark:text-slate-300">
                  {plan.features.map((feat) => (
                    <li key={feat} className="flex items-center gap-2">
                      <Check className="h-4 w-4 shrink-0 text-emerald-600" />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>

                {isPro ? (
                  !user ? (
                    <Link to="/login" className="block">
                      <Button className="w-full">Sign in to upgrade</Button>
                    </Link>
                  ) : isCurrent ? (
                    <Button variant="secondary" disabled className="w-full">
                      Active on your account
                    </Button>
                  ) : (
                    <Button
                      className="w-full"
                      isLoading={upgradeMutation.isPending}
                      onClick={() => upgradeMutation.mutate()}
                    >
                      Upgrade to PricePilot Pro
                    </Button>
                  )
                ) : (
                  <Link to="/explore" className="block">
                    <Button variant="secondary" className="w-full">
                      Browse products free
                    </Button>
                  </Link>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
