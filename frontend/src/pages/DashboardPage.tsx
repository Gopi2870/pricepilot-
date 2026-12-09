import { useQuery } from "@tanstack/react-query";
import { Bell, Heart, TrendingDown } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { trackingService } from "@/services/trackingService";
import { useAuthStore } from "@/stores/authStore";

export function DashboardPage() {
  const user = useAuthStore((s) => s.user);

  const { data: alerts = [] } = useQuery({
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

  if (!user) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Sign in to view your shopping dashboard
        </h1>
        <p className="mt-2 text-slate-600 dark:text-slate-300">
          Your saved wishlists, target price alerts, and personalized deals live here.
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

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Hi, {user.full_name.split(" ")[0]}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Here is a quick look at your tracked products and target alerts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={user.is_email_verified ? "success" : "warning"}>
            {user.is_email_verified ? "Email verified" : "Email verification pending"}
          </Badge>
          <Badge variant="info">{user.preferred_currency}</Badge>
        </div>
      </div>

      <div className="mt-8 grid gap-6 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-4 w-4 text-emerald-600" />
              Active Price Alerts
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold text-slate-900 dark:text-white">{alerts.length}</p>
            <Link to="/alerts" className="mt-2 inline-block text-sm font-medium text-emerald-600 hover:underline">
              Manage alerts →
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Heart className="h-4 w-4 text-emerald-600" />
              Wishlist Items
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold text-slate-900 dark:text-white">
              {wishlist?.items.length ?? 0}
            </p>
            <Link to="/alerts" className="mt-2 inline-block text-sm font-medium text-emerald-600 hover:underline">
              View wishlist →
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingDown className="h-4 w-4 text-emerald-600" />
              Unread Notifications
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold text-slate-900 dark:text-white">{unreadCount}</p>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              {unreadCount > 0 ? "You have new price-drop updates." : "You're all caught up."}
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
