export interface User {
  id: string;
  email: string;
  full_name: string;
  avatar_url: string | null;
  preferred_currency: string;
  is_active: boolean;
  is_email_verified: boolean;
  role: "shopper" | "premium" | "admin" | string;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface ProfileUpdatePayload {
  full_name?: string;
  preferred_currency?: string;
  avatar_url?: string | null;
}

export interface MessageResponse {
  message: string;
  debug_token?: string | null;
}
