import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { apiFetch, requireSuccess } from "./api";
import type { AuthUser, LoginCredentials, TokenResponse } from "./types";

type AuthContextValue = {
  token: string | null;
  user: AuthUser | null;
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

function isTokenResponse(value: unknown): value is TokenResponse {
  if (typeof value !== "object" || value === null) return false;
  const response = value as Record<string, unknown>;
  return (
    typeof response.access_token === "string" &&
    response.token_type === "bearer" &&
    typeof response.expires_in === "number"
  );
}

function isAuthUser(value: unknown): value is AuthUser {
  if (typeof value !== "object" || value === null) return false;
  const user = value as Record<string, unknown>;
  return (
    typeof user.id === "string" &&
    typeof user.username === "string" &&
    (user.role === "admin" || user.role === "viewer")
  );
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);

  const login = useCallback(async (credentials: LoginCredentials) => {
    try {
      const response = await apiFetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(credentials),
      });
      await requireSuccess(response);
      const tokenPayload: unknown = await response.json();
      if (!isTokenResponse(tokenPayload)) {
        throw new Error("The authentication service returned an invalid response.");
      }

      const profileResponse = await apiFetch(
        "/auth/me",
        { method: "GET" },
        tokenPayload.access_token,
      );
      await requireSuccess(profileResponse);
      const profile: unknown = await profileResponse.json();
      if (!isAuthUser(profile)) {
        throw new Error("The authentication service returned an invalid profile.");
      }
      setToken(tokenPayload.access_token);
      setUser(profile);
    } catch {
      setToken(null);
      setUser(null);
      throw new Error("Unable to sign in. Check your username and password.");
    }
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  const value = useMemo(() => ({ token, user, login, logout }), [token, user, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (context === null) {
    throw new Error("useAuth must be used within AuthProvider.");
  }
  return context;
}
