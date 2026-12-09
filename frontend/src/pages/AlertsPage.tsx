import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck, Heart, RefreshCw, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { trackingService } from "@/services/trackingService";
import { useAuthStore } from "@/stores/authStore";

export function AlertsPage() {
  const user = useAuthStore((s) => s.user);
  const queryClient = useQueryClient();

  const { data: alerts = [], isLoading: alertsLoading } = useQuery({
    queryKey: ["tracking", "alerts"],
    queryFn: () => trackingService.listAlerts(),
    enabled: Boolean(user),
  });

  const { data: wishlist } = useQuery({
    queryKey: ["tracking", "wishlist"],
    queryFn: () => trackingService.getWishlist(),
    enabled: Boolean(user),
  });

  const { data: notifications = [] } = useQuery({
    queryKey: ["tracking", "notifications"],
    queryFn: () => trackingService.listNotifications(),
    enabled: Boolean(user),
  });

  const evaluateMutation = useMutation({
    mutationFn: () => trackingService.evaluateAlerts(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tracking"] });
    },
  });

  const deleteAlertMutation = useMutation({
    mutationFn: (id: string) => trackingService.deleteAlert(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tracking", "alerts"] });
    },
  });

  const removeWishlistMutation = useMutation({
    mutationFn: (id: string) => trackingService.removeWishlistItem(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tracking", "wishlist"] });
    },
  });

  const markAllReadMutation = useMutation({
    mutationFn: () => trackingService.markAllNotificationsRead(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tracking", "notifications"] });
    },
  });

  if (!user) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Sign in to manage price alerts and wishlists
        </h1>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          Set your target price on any product and we&apos;ll notify you the moment a store drops
          into your budget.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Link to="/login">
            <Button>Sign in</Button>
          </Link>
          <Link to="/register">
            <Button variant="secondary">Create account</Button>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Price Alerts &amp; Wishlist
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Track target prices, review recent drops, and keep your saved items organized.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          isLoading={evaluateMutation.isPending}
          onClick={() => evaluateMutation.mutate()}
        >
          <RefreshCw className="h-4 w-4" />
          Check for price drops
        </Button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-4 w-4 text-emerald-600" />
              Your Price Alerts ({alerts.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {alertsLoading ? (
              <p className="text-sm text-slate-500">Loading your alerts...</p>
            ) : alerts.length === 0 ? (
              <div className="py-6 text-center text-sm text-slate-500 dark:text-slate-400">
                <p>You haven&apos;t set any price alerts yet.</p>
                <Link to="/explore" className="mt-3 inline-block font-medium text-emerald-600 hover:underline">
                  Browse products to start tracking →
                </Link>
              </div>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-slate-800">
                {alerts.map((alert) => {
                  const targetMet =
                    alert.current_best_price !== null &&
                    Number(alert.current_best_price) <= Number(alert.target_price);
                  return (
                    <div key={alert.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                      <div>
                        <Link
                          to={`/products/${alert.product_slug}`}
                          className="font-medium text-slate-900 hover:text-emerald-600 dark:text-white"
                        >
                          {alert.product_title}
                        </Link>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          Target: ${alert.target_price} · Current best:{" "}
                          {alert.current_best_price ? `$${alert.current_best_price}` : "—"}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant={targetMet ? "success" : "neutral"}>
                          {targetMet ? "Target met" : "Watching"}
                        </Badge>
                        <Button
                          variant="ghost"
                          size="sm"
                          aria-label={`Delete alert for ${alert.product_title}`}
                          onClick={() => deleteAlertMutation.mutate(alert.id)}
                        >
                          <Trash2 className="h-4 w-4 text-rose-500" />
                        </Button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Heart className="h-4 w-4 text-emerald-600" />
              Saved Wishlist ({wishlist?.items.length ?? 0})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {!wishlist || wishlist.items.length === 0 ? (
              <div className="py-6 text-center text-sm text-slate-500 dark:text-slate-400">
                <p>Your wishlist is empty right now.</p>
                <Link to="/explore" className="mt-3 inline-block font-medium text-emerald-600 hover:underline">
                  Find products to save →
                </Link>
              </div>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-slate-800">
                {wishlist.items.map((item) => (
                  <div key={item.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                    <div>
                      <Link
                        to={`/products/${item.product_slug}`}
                        className="font-medium text-slate-900 hover:text-emerald-600 dark:text-white"
                      >
                        {item.product_title}
                      </Link>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {item.variant_title} · Best price:{" "}
                        {item.current_best_price ? `$${item.current_best_price}` : "—"}
                      </p>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`Remove ${item.product_title} from wishlist`}
                      onClick={() => removeWishlistMutation.mutate(item.id)}
                    >
                      <Trash2 className="h-4 w-4 text-slate-400 hover:text-rose-500" />
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle>Recent Notifications ({notifications.length})</CardTitle>
          {notifications.some((n) => !n.is_read) ? (
            <Button variant="ghost" size="sm" onClick={() => markAllReadMutation.mutate()}>
              <CheckCheck className="h-4 w-4" />
              Mark all read
            </Button>
          ) : null}
        </CardHeader>
        <CardContent>
          {notifications.length === 0 ? (
            <p className="text-sm text-slate-500 dark:text-slate-400">
              No notifications yet. When a tracked item drops to your target price, it will appear
              here.
            </p>
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {notifications.map((notif) => (
                <div key={notif.id} className="flex items-start justify-between gap-4 py-3 first:pt-0 last:pb-0">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-slate-900 dark:text-white">
                        {notif.title}
                      </span>
                      {!notif.is_read ? <Badge variant="success">New</Badge> : null}
                    </div>
                    <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{notif.body}</p>
                  </div>
                  {notif.action_url ? (
                    <Link to={notif.action_url}>
                      <Button variant="secondary" size="sm">
                        View offer
                      </Button>
                    </Link>
                  ) : null}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
