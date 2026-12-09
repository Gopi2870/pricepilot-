import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui";
import { adminService } from "@/services/adminService";

export function AdminDashboardPage() {
  const { data: overview, isLoading, isError } = useQuery({
    queryKey: ["admin", "overview"],
    queryFn: () => adminService.getOverview(),
  });

  const { data: affiliates } = useQuery({
    queryKey: ["admin", "affiliates"],
    queryFn: () => adminService.getAffiliateAnalytics(),
  });

  const metrics = [
    {
      label: "Registered Users",
      value: overview ? String(overview.total_users) : "—",
      note: overview ? `${overview.active_users} active` : "Loading...",
    },
    {
      label: "Catalog Products",
      value: overview ? String(overview.total_products) : "—",
      note: overview ? `${overview.total_stores} connected stores` : "Loading...",
    },
    {
      label: "Active Price Alerts",
      value: overview ? String(overview.active_alerts) : "—",
      note: overview ? `${overview.ai_model_versions} AI model versions` : "Loading...",
    },
    {
      label: "Total Revenue",
      value: overview
        ? `$${(Number(overview.subscription_revenue) + Number(overview.affiliate_commission)).toFixed(2)}`
        : "—",
      note: affiliates
        ? `${affiliates.total_clicks} clicks · ${affiliates.conversion_rate_percent}% conv`
        : "Subscriptions + affiliates",
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">System Overview</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
          Monitor catalog ingestion, store feeds, AI forecasting models, and platform revenue.
        </p>
      </div>

      {isError ? (
        <Card>
          <CardContent className="py-8 text-sm text-rose-600">
            Admin access is required to view live platform metrics. Sign in with an admin account.
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {metrics.map((item) => (
          <Card key={item.label} className={isLoading ? "animate-pulse" : ""}>
            <CardHeader>
              <CardTitle>{item.label}</CardTitle>
              <CardDescription>{item.note}</CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold text-slate-900 dark:text-white">{item.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
