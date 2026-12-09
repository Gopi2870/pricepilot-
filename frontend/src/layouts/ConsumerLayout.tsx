import { Bell, Bot, Compass, Crown, LogOut, ShieldCheck, Tag } from "lucide-react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { Button, ThemeToggle } from "@/components/ui";
import { authService } from "@/services/authService";
import { useAuthStore } from "@/stores/authStore";

export function ConsumerLayout() {
  const { user, refreshToken, clearSession } = useAuthStore();
  const navigate = useNavigate();

  async function handleLogout() {
    if (refreshToken) {
      try {
        await authService.logout(refreshToken);
      } catch {
        // Clear local session even if the server token already expired.
      }
    }
    clearSession();
    navigate("/");
  }

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `inline-flex items-center gap-1.5 text-sm font-medium transition ${
      isActive
        ? "text-emerald-600 dark:text-emerald-400"
        : "text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white"
    }`;

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-8">
            <Link to="/" className="flex items-center gap-2 text-lg font-bold tracking-tight">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-sm font-bold text-white">
                P
              </span>
              <span>PricePilot</span>
            </Link>
            <nav className="hidden items-center gap-6 md:flex">
              <NavLink to="/explore" className={navLinkClass}>
                <Compass className="h-4 w-4" />
                Explore
              </NavLink>
              <NavLink to="/deals" className={navLinkClass}>
                <Tag className="h-4 w-4" />
                Verified Deals
              </NavLink>
              <NavLink to="/alerts" className={navLinkClass}>
                <Bell className="h-4 w-4" />
                Price Alerts
              </NavLink>
              <NavLink to="/assistant" className={navLinkClass}>
                <Bot className="h-4 w-4" />
                Assistant
              </NavLink>
              <NavLink to="/pricing" className={navLinkClass}>
                <Crown className="h-4 w-4" />
                Pro
              </NavLink>
            </nav>
          </div>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            {user ? (
              <>
                {user.role === "admin" ? (
                  <Link
                    to="/admin"
                    className="hidden items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 sm:inline-flex dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                    Admin
                  </Link>
                ) : null}
                <Link to="/dashboard">
                  <Button variant="secondary" size="sm">
                    {user.full_name.split(" ")[0]}
                  </Button>
                </Link>
                <Button variant="ghost" size="sm" onClick={handleLogout} aria-label="Sign out">
                  <LogOut className="h-4 w-4" />
                </Button>
              </>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="ghost" size="sm">
                    Sign in
                  </Button>
                </Link>
                <Link to="/register">
                  <Button variant="primary" size="sm">
                    Get started
                  </Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <div className="flex-1">
        <Outlet />
      </div>

      <footer className="border-t border-slate-200 bg-white py-8 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-400">
        <div className="mx-auto flex max-w-6xl flex-col justify-between gap-4 px-4 sm:flex-row sm:px-6">
          <p>PricePilot — Honest price history and smart shopping guidance.</p>
          <p>Simulated development catalog is clearly labeled when external APIs are offline.</p>
        </div>
      </footer>
    </div>
  );
}
