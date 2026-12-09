import { useQuery } from "@tanstack/react-query";
import { Badge, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { adminService } from "@/services/adminService";

export function AdminModelsPage() {
  const { data: models = [], isLoading } = useQuery({
    queryKey: ["admin", "models"],
    queryFn: () => adminService.listModels(),
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>AI Model Versions ({models.length})</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading model registry...</p>
        ) : models.length === 0 ? (
          <p className="text-sm text-slate-500">No AI model versions registered yet.</p>
        ) : (
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {models.map((m) => (
              <div key={m.id} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">
                    {m.model_name} v{m.version}
                  </p>
                  <p className="text-xs text-slate-500">
                    Algorithm: {m.algorithm} · Trained:{" "}
                    {new Date(m.trained_at).toLocaleDateString()}
                  </p>
                </div>
                <Badge variant={m.is_active ? "success" : "neutral"}>
                  {m.is_active ? "Active" : "Archived"}
                </Badge>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
