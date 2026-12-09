import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui";

const ADMIN_METRICS = [
  { label: "Catalog Products", value: "0", note: "Seed & provider sync in Phase 4" },
  { label: "Connected Stores", value: "0", note: "Provider adapters in Phase 4" },
  { label: "Active Price Alerts", value: "0", note: "Monitoring worker in Phase 5" },
  { label: "AI Model Versions", value: "0", note: "Forecasting registry in Phase 6" },
];

export function AdminDashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">System Overview</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
          Monitor catalog ingestion, store feeds, AI forecasting models, and platform health.
        </p>
      </div>

      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {ADMIN_METRICS.map((item) => (
          <Card key={item.label}>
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
