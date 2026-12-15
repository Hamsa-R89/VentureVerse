import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from './context/AuthContext';
import { AccessibilityProvider } from './context/AccessibilityContext';
import { ProtectedRoute } from './components/auth/ProtectedRoute';
import { AppShell } from './components/layout/AppShell';
import { LoadingScene } from './components/ui/Primitives';

// Eager public entry routes for fast first paint; heavy 3D/Chart workspaces are code-split via React.lazy()
const LandingPage = lazy(() => import('./pages/LandingPage').then((m) => ({ default: m.LandingPage })));
const LoginPage = lazy(() => import('./pages/auth/LoginPage').then((m) => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./pages/auth/RegisterPage').then((m) => ({ default: m.RegisterPage })));
const OnboardingPage = lazy(() => import('./pages/OnboardingPage').then((m) => ({ default: m.OnboardingPage })));
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const StartupSetupPage = lazy(() => import('./pages/StartupSetupPage').then((m) => ({ default: m.StartupSetupPage })));
const StartupHubPage = lazy(() => import('./pages/StartupHubPage').then((m) => ({ default: m.StartupHubPage })));
const MissionSelectionPage = lazy(() => import('./pages/MissionSelectionPage').then((m) => ({ default: m.MissionSelectionPage })));
const ConnectTheDotsPage = lazy(() => import('./pages/ConnectTheDotsPage').then((m) => ({ default: m.ConnectTheDotsPage })));
const DecisionArenaPage = lazy(() => import('./pages/DecisionArenaPage').then((m) => ({ default: m.DecisionArenaPage })));
const MarketingArenaPage = lazy(() => import('./pages/MarketingArenaPage').then((m) => ({ default: m.MarketingArenaPage })));
const FinanceManagementPage = lazy(() => import('./pages/FinanceManagementPage').then((m) => ({ default: m.FinanceManagementPage })));
const BoardroomCrisisPage = lazy(() => import('./pages/BoardroomCrisisPage').then((m) => ({ default: m.BoardroomCrisisPage })));
const BusinessMentorPage = lazy(() => import('./pages/BusinessMentorPage').then((m) => ({ default: m.BusinessMentorPage })));
const FrameworkWorkspacePage = lazy(() => import('./pages/FrameworkWorkspacePage').then((m) => ({ default: m.FrameworkWorkspacePage })));
const ReflectionsPage = lazy(() => import('./pages/ReflectionsPage').then((m) => ({ default: m.ReflectionsPage })));
const SessionResultsPage = lazy(() => import('./pages/SessionResultsPage').then((m) => ({ default: m.SessionResultsPage })));
const ProgressDashboardPage = lazy(() => import('./pages/ProgressDashboardPage').then((m) => ({ default: m.ProgressDashboardPage })));
const CompareSessionsPage = lazy(() => import('./pages/CompareSessionsPage').then((m) => ({ default: m.CompareSessionsPage })));
const EducatorDashboardPage = lazy(() => import('./pages/EducatorDashboardPage').then((m) => ({ default: m.EducatorDashboardPage })));
const ClassroomManagementPage = lazy(() => import('./pages/ClassroomManagementPage').then((m) => ({ default: m.ClassroomManagementPage })));
const ProfilePage = lazy(() => import('./pages/ProfilePage').then((m) => ({ default: m.ProfilePage })));
const TutorialPage = lazy(() => import('./pages/TutorialPage').then((m) => ({ default: m.TutorialPage })));
const StartupStudioPage = lazy(() => import('./pages/StartupStudioPage').then((m) => ({ default: m.StartupStudioPage })));
const StartupPortfolioPage = lazy(() => import('./pages/StartupPortfolioPage').then((m) => ({ default: m.StartupPortfolioPage })));
const AIAdvisorsPage = lazy(() => import('./pages/AIAdvisorsPage').then((m) => ({ default: m.AIAdvisorsPage })));
const ChooseJourneyPage = lazy(() => import('./pages/ChooseJourneyPage').then((m) => ({ default: m.ChooseJourneyPage })));
const StartupUniversePage = lazy(() => import('./pages/StartupUniversePage').then((m) => ({ default: m.StartupUniversePage })));
const ProgressJourneyPage = lazy(() => import('./pages/ProgressJourneyPage').then((m) => ({ default: m.ProgressJourneyPage })));
const AIPersonaSelectionPage = lazy(() => import('./pages/AIPersonaSelectionPage').then((m) => ({ default: m.AIPersonaSelectionPage })));
const StartupRushPage = lazy(() => import('./pages/StartupRushPage').then((m) => ({ default: m.StartupRushPage })));
const StartupCityPage = lazy(() => import('./pages/StartupCityPage').then((m) => ({ default: m.StartupCityPage })));
const CompanyHQPage = lazy(() => import('./pages/CompanyHQPage').then((m) => ({ default: m.CompanyHQPage })));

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
    <Suspense
      fallback={
        <div className="vv-ambient-bg flex min-h-screen items-center justify-center p-6">
          <div className="w-full max-w-md">
            <LoadingScene label="Loading VentureVerse 3D workspace..." />
          </div>
        </div>
      }
    >
      <Routes>
        {/* Public Screens 01 & 02 */}
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* Protected Global Platform Screens */}
        <Route path="/dashboard" element={<ProtectedShell><DashboardPage /></ProtectedShell>} />
        <Route path="/choose-journey" element={<ProtectedShell><ChooseJourneyPage /></ProtectedShell>} />
        <Route path="/universe" element={<ProtectedShell><StartupUniversePage /></ProtectedShell>} />
        <Route path="/play/startup-rush" element={<ProtectedShell><StartupRushPage /></ProtectedShell>} />
        <Route path="/play/city" element={<ProtectedShell><StartupCityPage /></ProtectedShell>} />
        <Route path="/play/hq" element={<ProtectedShell><CompanyHQPage /></ProtectedShell>} />
        <Route path="/journey" element={<ProtectedShell><ProgressJourneyPage /></ProtectedShell>} />
        <Route path="/tutorial" element={<ProtectedShell><TutorialPage /></ProtectedShell>} />
        <Route path="/startup-studio" element={<ProtectedShell><StartupStudioPage /></ProtectedShell>} />
        <Route path="/startups" element={<ProtectedShell><StartupPortfolioPage /></ProtectedShell>} />
        <Route path="/onboarding" element={<ProtectedShell><OnboardingPage /></ProtectedShell>} />
        <Route path="/startup-setup" element={<ProtectedShell><StartupSetupPage /></ProtectedShell>} />
        <Route path="/progress" element={<ProtectedShell><ProgressDashboardPage /></ProtectedShell>} />
        <Route path="/compare" element={<ProtectedShell><CompareSessionsPage /></ProtectedShell>} />
        <Route path="/educator" element={<ProtectedShell><EducatorDashboardPage /></ProtectedShell>} />
        <Route path="/classrooms" element={<ProtectedShell><ClassroomManagementPage /></ProtectedShell>} />
        <Route path="/profile" element={<ProtectedShell><ProfilePage /></ProtectedShell>} />

        {/* Protected Active Session Workspaces */}
        <Route path="/sessions/:sessionId/hub" element={<ProtectedShell><StartupHubPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/missions" element={<ProtectedShell><MissionSelectionPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/connect-the-dots" element={<ProtectedShell><ConnectTheDotsPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/decision-arena" element={<ProtectedShell><DecisionArenaPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/marketing-arena" element={<ProtectedShell><MarketingArenaPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/finance" element={<ProtectedShell><FinanceManagementPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/boardroom-crisis" element={<ProtectedShell><BoardroomCrisisPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/mentor" element={<ProtectedShell><BusinessMentorPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/personas" element={<ProtectedShell><AIPersonaSelectionPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/advisors" element={<ProtectedShell><AIAdvisorsPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/frameworks" element={<ProtectedShell><FrameworkWorkspacePage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/reflections" element={<ProtectedShell><ReflectionsPage /></ProtectedShell>} />
        <Route path="/sessions/:sessionId/results" element={<ProtectedShell><SessionResultsPage /></ProtectedShell>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class AppErrorBoundary extends React.Component<{ children: React.ReactNode }, ErrorBoundaryState> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error?.message || 'An unexpected rendering error occurred.',
    };
  }

  componentDidCatch(error: Error): void {
    console.error('[VentureVerse ErrorBoundary]', error);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="vv-ambient-bg flex min-h-screen items-center justify-center p-6 text-[#172C2B]">
          <div className="w-full max-w-lg rounded-2xl border border-[#C9E4DE] bg-[#FFFFFF]/92 p-6 shadow-xl backdrop-blur-xl">
            <h2 className="text-xl font-bold text-[#073B3A]">Workspace Recovery</h2>
            <p className="mt-2 text-sm text-[#6F8582]">
              This workspace encountered an unexpected error ({this.state.message}). Your saved data is safe.
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => this.setState({ hasError: false, message: '' })}
                className="rounded-xl bg-gradient-to-r from-[#087F80] to-[#12B8AE] px-4 py-2 text-sm font-semibold text-[#FFFFFF] hover:from-[#073B3A] hover:to-[#087F80]"
              >
                Retry Screen
              </button>
              <a
                href="/dashboard"
                className="rounded-xl border border-[#C9E4DE] bg-[#F3FAF8] px-4 py-2 text-sm font-semibold text-[#172C2B] hover:bg-[#DDF8F2]"
              >
                Return to Dashboard
              </a>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AccessibilityProvider>
        <AuthProvider>
          <BrowserRouter>
            <AppErrorBoundary>
              <AppRoutes />
            </AppErrorBoundary>
          </BrowserRouter>
        </AuthProvider>
      </AccessibilityProvider>
    </QueryClientProvider>
  );
}
