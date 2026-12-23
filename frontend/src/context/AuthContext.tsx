import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  attemptCookieTokenRefresh,
  clearAuthTokens,
  getAccessToken,
  hasStoredRefreshSession,
  registerSessionExpiredListener,
  setAuthTokens,
} from '../api/client';
import { authApi, learnerApi } from '../api/services';
import type { AuthUser, LearnerProfile } from '../types/api';

interface AuthContextValue {
  user: AuthUser | null;
  profile: LearnerProfile | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  sessionExpiredNotice: string | null;
  clearSessionExpiredNotice: () => void;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string, role?: 'learner' | 'educator') => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [profile, setProfile] = useState<LearnerProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionExpiredNotice, setSessionExpiredNotice] = useState<string | null>(null);

  const refreshProfile = useCallback(async () => {
    const me = await learnerApi.getMe();
    setUser(me.account);
    setProfile(me.profile);
  }, []);

  useEffect(() => {
    registerSessionExpiredListener(() => {
      setUser(null);
      setProfile(null);
      setSessionExpiredNotice('Your session expired. Please sign in again to continue.');
    });
    return () => registerSessionExpiredListener(null);
  }, []);

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      // Phase 11: Access token lives in memory; on reload/new tab, restore via HttpOnly refresh cookie + CSRF cookie.
      let hasToken = Boolean(getAccessToken());
      if (!hasToken && hasStoredRefreshSession()) {
        hasToken = await attemptCookieTokenRefresh();
      }
      if (!hasToken) {
        if (active) setIsLoading(false);
        return;
      }
      try {
        const me = await learnerApi.getMe();
        if (active) {
          setUser(me.account);
          setProfile(me.profile);
        }
      } catch {
        clearAuthTokens();
        if (active) {
          setUser(null);
          setProfile(null);
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    void bootstrap();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(
    async (email: string, password: string) => {
      setSessionExpiredNotice(null);
      const res = await authApi.login({ email, password });
      setAuthTokens(res.tokens);
      await refreshProfile();
    },
    [refreshProfile],
  );

  const register = useCallback(
    async (fullName: string, email: string, password: string, role: 'learner' | 'educator' = 'learner') => {
      setSessionExpiredNotice(null);
      const res = await authApi.register({ full_name: fullName, email, password, role });
      setAuthTokens(res.tokens);
      setUser(res.user);
      setProfile(res.profile);
    },
    [],
  );

  const logout = useCallback(async () => {
    try {
      if (getAccessToken()) {
        await authApi.logout();
      }
    } catch {
      // Clear in-memory client state even if server token was already expired
    } finally {
      clearAuthTokens();
      setUser(null);
      setProfile(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        isLoading,
        isAuthenticated: Boolean(user),
        sessionExpiredNotice,
        clearSessionExpiredNotice: () => setSessionExpiredNotice(null),
        login,
        register,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
