import { apiRequest } from "@/services/apiClient";
import type {
  AlertEvaluationSummary,
  CreatePriceAlertPayload,
  NotificationItem,
  PriceAlert,
  Wishlist,
  WishlistItem,
} from "@/types/tracking";
import type { MessageResponse } from "@/types/auth";

export const trackingService = {
  listAlerts(): Promise<PriceAlert[]> {
    return apiRequest<PriceAlert[]>("/tracking/alerts");
  },

  createAlert(payload: CreatePriceAlertPayload): Promise<PriceAlert> {
    return apiRequest<PriceAlert>("/tracking/alerts", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteAlert(alertId: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>(`/tracking/alerts/${alertId}`, {
      method: "DELETE",
    });
  },

  evaluateAlerts(): Promise<AlertEvaluationSummary> {
    return apiRequest<AlertEvaluationSummary>("/tracking/alerts/evaluate", {
      method: "POST",
    });
  },

  getWishlist(): Promise<Wishlist> {
    return apiRequest<Wishlist>("/tracking/wishlists");
  },

  addWishlistItem(variantId: string, notes?: string): Promise<WishlistItem> {
    return apiRequest<WishlistItem>("/tracking/wishlists/items", {
      method: "POST",
      body: JSON.stringify({ variant_id: variantId, notes }),
    });
  },

  removeWishlistItem(itemId: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>(`/tracking/wishlists/items/${itemId}`, {
      method: "DELETE",
    });
  },

  listNotifications(): Promise<NotificationItem[]> {
    return apiRequest<NotificationItem[]>("/tracking/notifications");
  },

  markNotificationRead(notificationId: string): Promise<NotificationItem> {
    return apiRequest<NotificationItem>(`/tracking/notifications/${notificationId}/read`, {
      method: "POST",
    });
  },

  markAllNotificationsRead(): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/tracking/notifications/read-all", {
      method: "POST",
    });
  },
};
