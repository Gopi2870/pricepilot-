import { create } from "zustand";
import type { AuthTokenResponse, User } from "@/types/auth";

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  setSession: (auth: AuthTokenResponse) => void;
  setUser: (user: User) => void;
  clearSession: () => void;
}

const STORAGE_KEY = "pricepilot-auth";

function loadPersistedAuth(): Pick<AuthState, "user" | "accessToken" | "refreshToken"> {
  if (typeof localStorage === "undefined" || typeof localStorage.getItem !== "function") {
    return { user: null, accessToken: null, refreshToken: null };
  }
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return { user: null, accessToken: null, refreshToken: null };
    }
    const parsed = JSON.parse(raw) as Partial<AuthState>;
    return {
      user: parsed.user ?? null,
      accessToken: parsed.accessToken ?? null,
      refreshToken: parsed.refreshToken ?? null,
    };
  } catch {
    return { user: null, accessToken: null, refreshToken: null };
  }
}

function persistAuth(state: Pick<AuthState, "user" | "accessToken" | "refreshToken">): void {
  if (typeof localStorage !== "undefined" && typeof localStorage.setItem === "function") {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }
}

const initial = loadPersistedAuth();

export const useAuthStore = create<AuthState>((set, get) => ({
  ...initial,
  setSession: (auth) => {
    const next = {
      user: auth.user,
      accessToken: auth.access_token,
      refreshToken: auth.refresh_token,
    };
    persistAuth(next);
    set(next);
  },
  setUser: (user) => {
    const next = {
      user,
      accessToken: get().accessToken,
      refreshToken: get().refreshToken,
    };
    persistAuth(next);
    set({ user });
  },
  clearSession: () => {
    if (typeof localStorage !== "undefined" && typeof localStorage.removeItem === "function") {
      localStorage.removeItem(STORAGE_KEY);
    }
    set({ user: null, accessToken: null, refreshToken: null });
  },
}));
