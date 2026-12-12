import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute } from './components/auth/ProtectedRoute';
import { AppShell } from './components/layout/AppShell';
import { LoginPage } from './pages/auth/LoginPage';
import { RegisterPage } from './pages/auth/RegisterPage';
import { OnboardingPage } from './pages/OnboardingPage';
import { StartupHubPage } from './pages/StartupHubPage';
import { ConnectTheDotsPage } from './pages/ConnectTheDotsPage';
import { DecisionArenaPage } from './pages/DecisionArenaPage';
import { MarketingArenaPage } from './pages/MarketingArenaPage';
import { BoardroomCrisisPage } from './pages/BoardroomCrisisPage';
import { BusinessMentorPage } from './pages/BusinessMentorPage';
import { FrameworkWorkspacePage } from './pages/FrameworkWorkspacePage';
import { ReflectionsPage } from './pages/ReflectionsPage';
import { SessionResultsPage } from './pages/SessionResultsPage';
import { ProgressDashboardPage } from './pages/ProgressDashboardPage';
import { CompareSessionsPage } from './pages/CompareSessionsPage';
import { ProfilePage } from './pages/ProfilePage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function ProtectedShell({ children }: { children: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <AppShell>{children}</AppShell>
    </ProtectedRoute>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route path="/onboarding" element={<ProtectedShell><OnboardingPage /></ProtectedShell>} />
      <Route path="/progress" element={<ProtectedShell><ProgressDashboardPage /></ProtectedShell>} />
      <Route path="/compare" element={<ProtectedShell><CompareSessionsPage /></ProtectedShell>} />
      <Route path="/profile" element={<ProtectedShell><ProfilePage /></ProtectedShell>} />

      <Route path="/sessions/:sessionId/hub" element={<ProtectedShell><StartupHubPage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/connect-the-dots" element={<ProtectedShell><ConnectTheDotsPage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/decision-arena" element={<ProtectedShell><DecisionArenaPage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/marketing-arena" element={<ProtectedShell><MarketingArenaPage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/boardroom-crisis" element={<ProtectedShell><BoardroomCrisisPage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/mentor" element={<ProtectedShell><BusinessMentorPage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/frameworks" element={<ProtectedShell><FrameworkWorkspacePage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/reflections" element={<ProtectedShell><ReflectionsPage /></ProtectedShell>} />
      <Route path="/sessions/:sessionId/results" element={<ProtectedShell><SessionResultsPage /></ProtectedShell>} />

      <Route path="/" element={<Navigate to="/onboarding" replace />} />
      <Route path="*" element={<Navigate to="/onboarding" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
