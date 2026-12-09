import { Bell, Heart, TrendingDown } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { useAuthStore } from "@/stores/authStore";

export function DashboardPage() {
  const user = useAuthStore((s) => s.user);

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
            <p className="text-3xl font-bold text-slate-900 dark:text-white">0</p>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              You haven&apos;t set any target prices yet.
            </p>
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
            <p className="text-3xl font-bold text-slate-900 dark:text-white">0</p>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Save products while browsing to compare price drops later.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingDown className="h-4 w-4 text-emerald-600" />
              Estimated Savings
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold text-slate-900 dark:text-white">$0.00</p>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              We&apos;ll calculate savings as you track offers across stores.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
