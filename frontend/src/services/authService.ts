import { apiRequest } from "@/services/apiClient";
import type {
  AuthTokenResponse,
  LoginPayload,
  MessageResponse,
  ProfileUpdatePayload,
  RegisterPayload,
  User,
} from "@/types/auth";

export const authService = {
  register(payload: RegisterPayload): Promise<AuthTokenResponse> {
    return apiRequest<AuthTokenResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  login(payload: LoginPayload): Promise<AuthTokenResponse> {
    return apiRequest<AuthTokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  logout(refreshToken: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  },

  getMe(): Promise<User> {
    return apiRequest<User>("/auth/me");
  },

  updateMe(payload: ProfileUpdatePayload): Promise<User> {
    return apiRequest<User>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  requestPasswordReset(email: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/auth/password-reset/request", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },
};
