import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { adminService } from "@/services/adminService";

export function AdminStoresPage() {
  const queryClient = useQueryClient();
  const { data: stores = [], isLoading } = useQuery({
    queryKey: ["admin", "stores"],
    queryFn: () => adminService.listStores(),
  });

  const toggleMutation = useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) =>
      adminService.updateStore(id, isActive),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "stores"] });
    },
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Stores &amp; Provider Feeds ({stores.length})</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading stores...</p>
        ) : (
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {stores.map((store) => (
              <div key={store.id} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div>
                  <p className="font-medium text-slate-900 dark:text-white">{store.name}</p>
                  <p className="text-xs text-slate-500">
                    {store.domain} · Provider: {store.provider_key} · Trust: {store.trust_score}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={store.is_active ? "success" : "warning"}>
                    {store.is_active ? "Active" : "Paused"}
                  </Badge>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => toggleMutation.mutate({ id: store.id, isActive: !store.is_active })}
                  >
                    {store.is_active ? "Pause" : "Enable"}
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
