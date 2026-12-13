import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Eye, EyeOff, GraduationCap, Lock, Mail, User } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { MiniatureHQNightScene } from '../../components/three/environments/MiniatureHQNightScene';
import { AICharacterCard } from '../../components/ai/AICharacterCard';
import { ErrorBanner, GlassPanel, GlowButton } from '../../components/ui/Primitives';

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState<'learner' | 'educator'>('learner');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<unknown>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (confirmPassword && password !== confirmPassword) {
      setError(new Error('Passwords do not match.'));
      return;
    }
    if (role !== 'learner' && role !== 'educator') {
      setError(new Error('Please select a valid account role (Student or Educator).'));
      return;
    }
    setSubmitting(true);
    try {
      await register(fullName.trim(), email.trim(), password, role);
      navigate(role === 'educator' ? '/classrooms' : '/onboarding', { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="vv-ambient-bg grid min-h-screen lg:grid-cols-12">
      {/* Left Split: Registration Form */}
      <div className="flex items-center justify-center px-4 py-12 lg:col-span-5 lg:px-10">
        <div className="w-full max-w-md space-y-6">
          <div>
            <Link to="/" className="inline-flex items-center gap-2 font-bold text-[#F5F7FF]">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#8B7CFF] to-[#37D6C0] text-xs font-extrabold text-[#0B1020]">
                VV
              </span>
              <span className="text-lg">VentureVerse</span>
            </Link>
            <h1 className="mt-5 text-2xl font-bold text-[#F5F7FF]">Create your VentureVerse account</h1>
            <p className="mt-1.5 text-sm text-[#9BA9C2]">
              Join as a Student to explore the 3D Startup Universe (QuickBite Tutorial or your own startup in any industry) or as an Educator to manage classrooms and cohort analytics.
            </p>
          </div>

          <GlassPanel elevated className="p-6 sm:p-7">
            {error ? (
              <div className="mb-4">
                <ErrorBanner error={error} title="Registration failed" />
              </div>
            ) : null}

            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              <fieldset>
                <legend className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Account role
                </legend>
                <div className="mt-1.5 grid grid-cols-2 gap-2.5" role="radiogroup" aria-label="Account role">
                  <label
                    className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${
                      role === 'learner'
                        ? 'border-[#8B7CFF] bg-[#8B7CFF]/15 text-[#F5F7FF]'
                        : 'border-white/15 bg-white/5 text-[#9BA9C2] hover:border-white/25'
                    }`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value="learner"
                      checked={role === 'learner'}
                      onChange={() => setRole('learner')}
                      className="sr-only"
                    />
                    <User className="h-4 w-4 text-[#37D6C0]" />
                    <span>Student</span>
                  </label>
                  <label
                    className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${
                      role === 'educator'
                        ? 'border-[#8B7CFF] bg-[#8B7CFF]/15 text-[#F5F7FF]'
                        : 'border-white/15 bg-white/5 text-[#9BA9C2] hover:border-white/25'
                    }`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value="educator"
                      checked={role === 'educator'}
                      onChange={() => setRole('educator')}
                      className="sr-only"
                    />
                    <GraduationCap className="h-4 w-4 text-[#8B7CFF]" />
                    <span>Educator</span>
                  </label>
                </div>
              </fieldset>

              <div>
                <label htmlFor="reg-name" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Full name
                </label>
                <div className="relative mt-1.5">
                  <User className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#9BA9C2]" />
                  <input
                    id="reg-name"
                    type="text"
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Aarav Sharma"
                    className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-sm"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="reg-email" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Email address
                </label>
                <div className="relative mt-1.5">
                  <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#9BA9C2]" />
                  <input
                    id="reg-email"
                    type="email"
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="aarav@university.edu"
                    className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-sm"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="reg-password" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Password
                </label>
                <div className="relative mt-1.5">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#9BA9C2]" />
                  <input
                    id="reg-password"
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={8}
                    autoComplete="new-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Min 8 chars, upper, lower, number, symbol"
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

              <div>
                <label htmlFor="reg-confirm" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Confirm password (optional check)
                </label>
                <div className="relative mt-1.5">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#9BA9C2]" />
                  <input
                    id="reg-confirm"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="new-password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Re-enter your password"
                    className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-sm"
                  />
                </div>
              </div>

              <GlowButton type="submit" disabled={submitting} className="w-full">
                <span>{submitting ? 'Creating account...' : 'Create account'}</span>
                <ArrowRight className="h-4 w-4" />
              </GlowButton>
            </form>

            <p className="mt-6 text-center text-xs text-[#9BA9C2]">
              Already have an account?{' '}
              <Link to="/login" className="font-semibold text-[#8B7CFF] hover:text-[#A78BFA]">
                Sign in
              </Link>
            </p>
          </GlassPanel>
        </div>
      </div>

      {/* Right Split: Realistic Nighttime Miniature HQ Arrival + AI Guide */}
      <div className="hidden flex-col justify-center gap-5 border-l border-white/10 bg-[#0B1020]/60 p-10 lg:col-span-7 lg:flex">
        <MiniatureHQNightScene mode="register" height={400} />
        <AICharacterCard
          agent="concept_connector"
          status="ready"
          compact
          message="Once registered, step inside your miniature startup headquarters to map departments, launch ventures, and lead boardroom decisions."
        />
      </div>
    </div>
  );
}
