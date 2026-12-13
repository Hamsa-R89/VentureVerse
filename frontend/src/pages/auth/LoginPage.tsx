import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ArrowRight, Eye, EyeOff, Lock, Mail } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { MiniatureHQNightScene } from '../../components/three/environments/MiniatureHQNightScene';
import { AICharacterCard } from '../../components/ai/AICharacterCard';
import { ErrorBanner, GlassPanel, GlowButton } from '../../components/ui/Primitives';

export function LoginPage() {
  const { login, sessionExpiredNotice, clearSessionExpiredNotice } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from || '/dashboard';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<unknown>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    clearSessionExpiredNotice();
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="vv-ambient-bg grid min-h-screen lg:grid-cols-12">
      {/* Left Split: Auth Form */}
      <div className="flex items-center justify-center px-4 py-12 lg:col-span-5 lg:px-10">
        <div className="w-full max-w-md space-y-6">
          <div>
            <Link to="/" className="inline-flex items-center gap-2 font-bold text-[#F5F7FF]">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#8B7CFF] to-[#37D6C0] text-xs font-extrabold text-[#0B1020]">
                VV
              </span>
              <span className="text-lg">VentureVerse</span>
            </Link>
            <h1 className="mt-5 text-2xl font-bold text-[#F5F7FF]">Sign in to VentureVerse</h1>
            <p className="mt-1.5 text-sm text-[#9BA9C2]">
              Resume your QuickBite Bengaluru startup simulation and learning analytics.
            </p>
          </div>

          <GlassPanel elevated className="p-6 sm:p-7">
            {sessionExpiredNotice ? (
              <div className="mb-4 rounded-xl border border-[#F6B94B]/40 bg-[#F6B94B]/10 p-3 text-xs text-[#FDE68A]">
                {sessionExpiredNotice}
              </div>
            ) : null}

            {error ? (
              <div className="mb-4">
                <ErrorBanner error={error} title="Unable to sign in" />
              </div>
            ) : null}

            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              <div>
                <label htmlFor="login-email" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Email address
                </label>
                <div className="relative mt-1.5">
                  <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#9BA9C2]" />
                  <input
                    id="login-email"
                    type="email"
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="student@university.edu"
                    className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-sm"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="login-password" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Password
                </label>
                <div className="relative mt-1.5">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#9BA9C2]" />
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    required
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-xl border py-2.5 pl-9 pr-10 text-sm"
                  />
                  <button
                    type="button"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-2.5 text-[#9BA9C2] hover:text-[#F5F7FF]"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <GlowButton type="submit" disabled={submitting} className="w-full">
                <span>{submitting ? 'Signing in...' : 'Sign in'}</span>
                <ArrowRight className="h-4 w-4" />
              </GlowButton>
            </form>

            <p className="mt-6 text-center text-xs text-[#9BA9C2]">
              New to VentureVerse?{' '}
              <Link to="/register" className="font-semibold text-[#8B7CFF] hover:text-[#A78BFA]">
                Create a learner account
              </Link>
            </p>
          </GlassPanel>
        </div>
      </div>

      {/* Right Split: Realistic Nighttime Miniature Startup HQ + AI Mentor */}
      <div className="hidden flex-col justify-center gap-5 border-l border-white/10 bg-[#0B1020]/60 p-10 lg:col-span-7 lg:flex">
        <MiniatureHQNightScene mode="login" height={400} />
        <AICharacterCard
          agent="business_mentor"
          status="ready"
          compact
          message="Welcome back, Founder. Sign in to enter your miniature startup headquarters and review persisted financial telemetry."
        />
      </div>
    </div>
  );
}
