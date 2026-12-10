import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { AdminLayout } from "@/layouts/AdminLayout";
import { ConsumerLayout } from "@/layouts/ConsumerLayout";
import { AdminAuditLogsPage } from "@/pages/admin/AdminAuditLogsPage";
import { AdminModelsPage } from "@/pages/admin/AdminModelsPage";
import { AdminPipelinesPage } from "@/pages/admin/AdminPipelinesPage";
import { AdminRevenuePage } from "@/pages/admin/AdminRevenuePage";
import { AdminStoresPage } from "@/pages/admin/AdminStoresPage";
import { AdminUsersPage } from "@/pages/admin/AdminUsersPage";
import { AdminDashboardPage } from "@/pages/AdminDashboardPage";
import { AlertsPage } from "@/pages/AlertsPage";
import { AssistantPage } from "@/pages/AssistantPage";
import { ComparePage } from "@/pages/ComparePage";
import { DashboardPage } from "@/pages/DashboardPage";
import { DealsPage } from "@/pages/DealsPage";
import { ExplorePage } from "@/pages/ExplorePage";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { PricingPage } from "@/pages/PricingPage";
import { ProductDetailPage } from "@/pages/ProductDetailPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { RecommendationsPage } from "@/pages/RecommendationsPage";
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
            <Route path="/deals" element={<DealsPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/recommendations" element={<RecommendationsPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/pricing" element={<PricingPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>

          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<AdminDashboardPage />} />
            <Route path="users" element={<AdminUsersPage />} />
            <Route path="stores" element={<AdminStoresPage />} />
            <Route path="models" element={<AdminModelsPage />} />
            <Route path="pipelines" element={<AdminPipelinesPage />} />
            <Route path="revenue" element={<AdminRevenuePage />} />
            <Route path="audit" element={<AdminAuditLogsPage />} />
            <Route
              path="products"
              element={
                <UpcomingSection
                  title="Catalog Management"
                  description="Use Explore -> Sync dev catalog or provider ingestion pipelines to manage catalog items."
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
