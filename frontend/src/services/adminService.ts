import { apiRequest } from "@/services/apiClient";
import type {
  AdminModelVersion,
  AdminOverview,
  AdminStore,
  AdminUser,
  AuditLogEntry,
} from "@/types/admin";
import type { AffiliateAnalytics } from "@/types/commerce";

export const adminService = {
  getOverview(): Promise<AdminOverview> {
    return apiRequest<AdminOverview>("/admin/overview");
  },

  getAffiliateAnalytics(): Promise<AffiliateAnalytics> {
    return apiRequest<AffiliateAnalytics>("/commerce/affiliates/analytics");
  },

  listUsers(): Promise<AdminUser[]> {
    return apiRequest<AdminUser[]>("/admin/users");
  },

  updateUser(userId: string, payload: { is_active?: boolean; role?: string }): Promise<AdminUser> {
    return apiRequest<AdminUser>(`/admin/users/${userId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  listStores(): Promise<AdminStore[]> {
    return apiRequest<AdminStore[]>("/admin/stores");
  },

  updateStore(storeId: string, isActive: boolean): Promise<AdminStore> {
    return apiRequest<AdminStore>(`/admin/stores/${storeId}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: isActive }),
    });
  },

  listModels(): Promise<AdminModelVersion[]> {
    return apiRequest<AdminModelVersion[]>("/admin/models");
  },

  listAuditLogs(): Promise<AuditLogEntry[]> {
    return apiRequest<AuditLogEntry[]>("/admin/audit-logs");
  },
};
