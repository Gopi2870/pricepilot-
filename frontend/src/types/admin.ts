export interface AdminOverview {
  total_users: number;
  active_users: number;
  total_products: number;
  total_stores: number;
  active_alerts: number;
  ai_model_versions: number;
  subscription_revenue: string;
  affiliate_commission: string;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_email_verified: boolean;
  created_at: string;
}

export interface AdminStore {
  id: string;
  name: string;
  slug: string;
  domain: string;
  provider_key: string;
  is_active: boolean;
  trust_score: string;
}

export interface AdminModelVersion {
  id: string;
  model_name: string;
  version: string;
  algorithm: string;
  metrics: Record<string, unknown>;
  is_active: boolean;
  trained_at: string;
}

export interface AuditLogEntry {
  id: string;
  actor_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
}
