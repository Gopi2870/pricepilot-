import { useQuery } from "@tanstack/react-query";
import { Badge, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { adminService } from "@/services/adminService";

export function AdminAuditLogsPage() {
  const { data: logs = [], isLoading } = useQuery({
    queryKey: ["admin", "audit-logs"],
    queryFn: () => adminService.listAuditLogs(),
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Security &amp; Admin Audit Logs</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading audit trail...</p>
        ) : logs.length === 0 ? (
          <p className="text-sm text-slate-500">No audit events recorded yet.</p>
        ) : (
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {logs.map((entry) => (
              <div key={entry.id} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="info">{entry.action}</Badge>
                    <span className="text-xs text-slate-500">
                      {entry.entity_type} {entry.entity_id ? `(${entry.entity_id})` : ""}
                    </span>
                  </div>
                </div>
                <span className="text-xs text-slate-400">
                  {new Date(entry.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
