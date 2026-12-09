import { Activity, BarChart3, Boxes, Shield, Store, Users } from "lucide-react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { ThemeToggle } from "@/components/ui";

export function AdminLayout() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
      isActive
        ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
        : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
    }`;

  return (
    <div className="flex min-h-screen bg-slate-100 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <aside className="hidden w-64 flex-col border-r border-slate-200 bg-white p-4 md:flex dark:border-slate-800 dark:bg-slate-900">
        <Link to="/" className="mb-6 flex items-center gap-2 px-2 text-lg font-bold">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-sm text-white dark:bg-emerald-500 dark:text-slate-950">
            P
          </span>
          <span>PricePilot Ops</span>
        </Link>
        <nav className="flex flex-1 flex-col gap-1">
          <NavLink to="/admin" end className={linkClass}>
            <BarChart3 className="h-4 w-4" />
            Overview
          </NavLink>
          <NavLink to="/admin/products" className={linkClass}>
            <Boxes className="h-4 w-4" />
            Products
          </NavLink>
          <NavLink to="/admin/stores" className={linkClass}>
            <Store className="h-4 w-4" />
            Stores & Feeds
          </NavLink>
          <NavLink to="/admin/users" className={linkClass}>
            <Users className="h-4 w-4" />
            Users
          </NavLink>
          <NavLink to="/admin/models" className={linkClass}>
            <Activity className="h-4 w-4" />
            AI Models
          </NavLink>
          <NavLink to="/admin/audit" className={linkClass}>
            <Shield className="h-4 w-4" />
            Audit Logs
          </NavLink>
        </nav>
        <div className="border-t border-slate-200 pt-4 dark:border-slate-800">
          <Link to="/" className="text-xs font-medium text-emerald-600 hover:underline">
            ← Return to storefront
          </Link>
        </div>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-slate-200 bg-white px-6 dark:border-slate-800 dark:bg-slate-900">
          <span className="text-sm font-medium text-slate-600 dark:text-slate-300">
            Administration Console
          </span>
          <ThemeToggle />
        </header>
        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
