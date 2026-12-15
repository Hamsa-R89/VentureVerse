import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { KeyRound, Save, UserCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { learnerApi } from '../api/services';
import { Card, ErrorBanner, SuccessBanner } from '../components/ui/Primitives';

export function ProfilePage() {
  const { user, profile, refreshProfile } = useAuth();

  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [institution, setInstitution] = useState(profile?.institution ?? '');
  const [academicLevel, setAcademicLevel] = useState(profile?.academic_level ?? '');
  const [experienceLevel, setExperienceLevel] = useState<'beginner' | 'intermediate' | 'advanced'>(
    profile?.experience_level ?? 'beginner',
  );
  const [learningGoals, setLearningGoals] = useState(profile?.learning_goals ?? '');
  const [profileSaved, setProfileSaved] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [passwordSaved, setPasswordSaved] = useState<string | null>(null);

  const updateMutation = useMutation({
    mutationFn: () =>
      learnerApi.updateMe({
        full_name: fullName.trim() || undefined,
        institution: institution.trim() || null,
        academic_level: academicLevel.trim() || null,
        experience_level: experienceLevel,
        learning_goals: learningGoals.trim() || null,
      }),
    onSuccess: async () => {
      await refreshProfile();
      setProfileSaved('Learner profile updated and persisted.');
    },
  });

  const passwordMutation = useMutation({
    mutationFn: () =>
      learnerApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      }),
    onSuccess: (res) => {
      setCurrentPassword('');
      setNewPassword('');
      setPasswordSaved(res.message);
    },
  });

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#172C2B]">Learner Profile & Security</h1>
        <p className="mt-1 text-sm text-[#6F8582]">
          Manage your account details, academic background, and password.
        </p>
      </div>

      <Card className="p-6">
        <div className="mb-4 flex items-center gap-2">
          <UserCircle className="h-5 w-5 text-[#087F80]" />
          <h2 className="text-lg font-semibold text-[#172C2B]">Profile Details</h2>
        </div>

        {profileSaved ? (
          <div className="mb-4">
            <SuccessBanner message={profileSaved} />
          </div>
        ) : null}
        {updateMutation.error ? (
          <div className="mb-4">
            <ErrorBanner error={updateMutation.error} />
          </div>
        ) : null}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            setProfileSaved(null);
            updateMutation.mutate();
          }}
          className="grid gap-4 sm:grid-cols-2"
        >
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-[#172C2B]" htmlFor="prof-name">
              Full name
            </label>
            <input
              id="prof-name"
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#172C2B]" htmlFor="prof-inst">
              Institution / University
            </label>
            <input
              id="prof-inst"
              type="text"
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              placeholder="e.g., IIM Bengaluru"
              className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#172C2B]" htmlFor="prof-level">
              Academic level
            </label>
            <input
              id="prof-level"
              type="text"
              value={academicLevel}
              onChange={(e) => setAcademicLevel(e.target.value)}
              placeholder="e.g., Undergraduate / MBA"
              className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#172C2B]" htmlFor="prof-exp">
              Business simulation experience
            </label>
            <select
              id="prof-exp"
              value={experienceLevel}
              onChange={(e) =>
                setExperienceLevel(e.target.value as 'beginner' | 'intermediate' | 'advanced')
              }
              className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-[#172C2B]" htmlFor="prof-goals">
              Learning goals
            </label>
            <textarea
              id="prof-goals"
              rows={3}
              value={learningGoals}
              onChange={(e) => setLearningGoals(e.target.value)}
              placeholder="What startup finance, operations, or marketing concepts do you want to master?"
              className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <button
              type="submit"
              disabled={updateMutation.isPending}
              className="inline-flex items-center gap-2 rounded-lg bg-[#FFFFFF] px-4 py-2 text-sm font-semibold text-[#172C2B] hover:bg-indigo-700 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              <span>{updateMutation.isPending ? 'Saving...' : 'Save profile'}</span>
            </button>
          </div>
        </form>
      </Card>

      <Card className="p-6">
        <div className="mb-4 flex items-center gap-2">
          <KeyRound className="h-5 w-5 text-[#087F80]" />
          <h2 className="text-lg font-semibold text-[#172C2B]">Change Password</h2>
        </div>

        {passwordSaved ? (
          <div className="mb-4">
            <SuccessBanner message={passwordSaved} />
          </div>
        ) : null}
        {passwordMutation.error ? (
          <div className="mb-4">
            <ErrorBanner error={passwordMutation.error} />
          </div>
        ) : null}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPasswordSaved(null);
            passwordMutation.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-sm font-medium text-[#172C2B]" htmlFor="curr-pass">
              Current password
            </label>
            <input
              id="curr-pass"
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-[#172C2B]" htmlFor="new-pass">
              New password
            </label>
            <input
              id="new-pass"
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={passwordMutation.isPending}
            className="rounded-lg bg-[#087F80] text-[#073B3A] font-bold px-4 py-2 text-sm font-semibold text-[#FFFFFF] hover:bg-[#087F80] disabled:opacity-60"
          >
            {passwordMutation.isPending ? 'Updating...' : 'Update password'}
          </button>
        </form>
      </Card>
    </div>
  );
}
