import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { AdminLayout } from "@/layouts/AdminLayout";
import { ConsumerLayout } from "@/layouts/ConsumerLayout";
import { AdminDashboardPage } from "@/pages/AdminDashboardPage";
import { ComparePage } from "@/pages/ComparePage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ExplorePage } from "@/pages/ExplorePage";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import { ProductDetailPage } from "@/pages/ProductDetailPage";
import { RegisterPage } from "@/pages/RegisterPage";

const queryClient = new QueryClient();

function UpcomingSection({ title, description }: { title: string; description: string }) {
  return (
    <div className="mx-auto max-w-4xl px-4 py-14 sm:px-6">
      <Link to="/" className="text-sm font-medium text-emerald-600 hover:underline">
        ← Back to home
      </Link>
      <h1 className="mt-4 text-3xl font-bold text-slate-900 dark:text-white">{title}</h1>
      <p className="mt-2 text-slate-600 dark:text-slate-300">{description}</p>
    </div>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<ConsumerLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/explore" element={<ExplorePage />} />
            <Route path="/products/:slug" element={<ProductDetailPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route
              path="/deals"
              element={
                <UpcomingSection
                  title="Verified Deals"
                  description="Genuine discount verification and historical price checks are coming in Phase 6."
                />
              }
            />
            <Route
              path="/alerts"
              element={
                <UpcomingSection
                  title="Price Alerts"
                  description="Target-price tracking and instant drop notifications are coming in Phase 5."
                />
              }
            />
          </Route>

          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<AdminDashboardPage />} />
            <Route
              path="*"
              element={
                <UpcomingSection
                  title="Admin Module"
                  description="Detailed admin management views are being built in Phase 10."
                />
              }
            />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
