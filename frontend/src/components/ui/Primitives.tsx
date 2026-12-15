import React from 'react';
import { AlertCircle, CheckCircle2, Info, Loader2, ShieldAlert } from 'lucide-react';
import { ApiError } from '../../api/client';

export function GlassPanel({
  children,
  className = '',
  elevated = false,
}: {
  children: React.ReactNode;
  className?: string;
  elevated?: boolean;
}) {
  return (
    <div
      className={`rounded-2xl ${elevated ? 'vv-glass-elevated' : 'vv-glass'} ${className}`}
    >
      {children}
    </div>
  );
}

/** Backward-compatible alias styled in the Teal Fusion GlassPanel design system. */
export const Card = GlassPanel;

export function GlowButton({
  children,
  variant = 'primary',
  className = '',
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
}) {
  const styles: Record<string, string> = {
    primary:
      'bg-gradient-to-r from-[#087F80] to-[#12B8AE] text-[#FFFFFF] hover:from-[#073B3A] hover:to-[#087F80] shadow-sm',
    secondary:
      'bg-[#DDF8F2] text-[#073B3A] border border-[#12B8AE]/45 hover:bg-[#12B8AE]/20',
    ghost:
      'bg-[#FFFFFF]/85 text-[#172C2B] border border-[#C9E4DE] hover:bg-[#DDF8F2]/70',
    danger:
      'bg-[#D9435F]/12 text-[#B82843] border border-[#D9435F]/35 hover:bg-[#D9435F]/20',
  };
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition-all disabled:cursor-not-allowed disabled:opacity-50 ${styles[variant]} ${className}`}
    >
      {children}
    </button>
  );
}

export function Badge({
  children,
  variant = 'slate',
}: {
  children: React.ReactNode;
  variant?: 'slate' | 'indigo' | 'emerald' | 'amber' | 'rose' | 'teal';
}) {
  const styles: Record<string, string> = {
    slate: 'bg-[#F3FAF8] text-[#6F8582] border-[#C9E4DE]',
    indigo: 'bg-[#DDF8F2] text-[#087F80] border-[#12B8AE]/40',
    teal: 'bg-[#DDF8F2] text-[#073B3A] border-[#12B8AE]/50',
    emerald: 'bg-[#12B8AE]/15 text-[#073B3A] border-[#12B8AE]/45',
    amber: 'bg-[#0B5552]/10 text-[#0B5552] border-[#0B5552]/30',
    rose: 'bg-[#D9435F]/12 text-[#B82843] border-[#D9435F]/35',
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${styles[variant]}`}
    >
      {children}
    </span>
  );
}

export function StatusIndicator({
  status,
  label,
}: {
  status: 'online' | 'active' | 'warning' | 'critical' | 'locked';
  label: string;
}) {
  const dotColor: Record<string, string> = {
    online: 'bg-[#12B8AE] shadow-[0_0_6px_rgba(18,184,174,0.55)]',
    active: 'bg-[#087F80] shadow-[0_0_6px_rgba(8,127,128,0.45)]',
    warning: 'bg-[#0B5552]',
    critical: 'bg-[#D9435F]',
    locked: 'bg-[#6F8582]',
  };
  return (
    <span className="inline-flex items-center gap-2 text-xs font-medium text-[#6F8582]">
      <span className={`h-2 w-2 rounded-full ${dotColor[status]}`} />
      <span>{label}</span>
    </span>
  );
}

export function AnimatedProgressBar({
  value,
  max = 100,
  label,
  tone = 'primary',
}: {
  value: number;
  max?: number;
  label?: string;
  tone?: 'primary' | 'teal' | 'positive' | 'warning';
}) {
  const pct = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
  const barColor: Record<string, string> = {
    primary: 'bg-gradient-to-r from-[#087F80] to-[#12B8AE]',
    teal: 'bg-gradient-to-r from-[#12B8AE] to-[#39E6D0]',
    positive: 'bg-[#087F80]',
    warning: 'bg-[#0B5552]',
  };
  return (
    <div>
      {label ? (
        <div className="mb-1.5 flex items-center justify-between text-xs">
          <span className="text-[#6F8582]">{label}</span>
          <span className="font-semibold text-[#172C2B] tabular-nums">{pct.toFixed(0)}%</span>
        </div>
      ) : null}
      <div className="h-2 w-full overflow-hidden rounded-full bg-[#DDF8F2]">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor[tone]}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export function MetricTile({
  label,
  value,
  subtext,
  tone = 'default',
}: {
  label: string;
  value: string;
  subtext?: string;
  tone?: 'default' | 'positive' | 'warning' | 'danger';
}) {
  const valueTone =
    tone === 'positive'
      ? 'text-[#087F80]'
      : tone === 'warning'
        ? 'text-[#0B5552]'
        : tone === 'danger'
          ? 'text-[#B82843]'
          : 'text-[#172C2B]';

  return (
    <div className="vv-glass rounded-2xl p-4 transition-colors hover:border-[#12B8AE]">
      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#6F8582]">{label}</p>
      <p className={`mt-1.5 text-xl font-bold tabular-nums ${valueTone}`}>{value}</p>
      {subtext ? <p className="mt-1 text-xs text-[#6F8582]">{subtext}</p> : null}
    </div>
  );
}

export const MetricCard = MetricTile;

export function ChartPanel({
  title,
  subtitle,
  badge,
  children,
}: {
  title: string;
  subtitle?: string;
  badge?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <GlassPanel className="p-5 sm:p-6">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-[#172C2B]">{title}</h2>
          {subtitle ? <p className="mt-0.5 text-xs text-[#6F8582]">{subtitle}</p> : null}
        </div>
        {badge}
      </div>
      {children}
    </GlassPanel>
  );
}

export function LoadingBlock({ label = 'Loading workspace data...' }: { label?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="vv-glass flex flex-col items-center justify-center rounded-2xl py-16 text-[#6F8582]"
    >
      <Loader2 className="h-7 w-7 animate-spin text-[#12B8AE]" />
      <p className="mt-3 text-sm font-medium text-[#172C2B]">{label}</p>
    </div>
  );
}

export const LoadingScene = LoadingBlock;

export function ErrorBanner({
  error,
  onRetry,
  title,
}: {
  error: unknown;
  onRetry?: () => void;
  title?: string;
}) {
  const isApi = error instanceof ApiError;
  const status = isApi ? error.status : null;
  const retryAfter = isApi ? error.retryAfter : null;
  const message =
    error instanceof Error ? error.message : 'An unexpected error occurred while communicating with the server.';

  const isRateLimit = status === 429;
  const isUnavailable = status === 503 || status === 502;

  const heading =
    title ||
    (isRateLimit
      ? 'Rate limit reached'
      : isUnavailable
        ? 'AI or backend service temporarily unavailable'
        : 'Request could not be completed');

  return (
    <div
      role="alert"
      className={`rounded-2xl border p-4 ${
        isRateLimit || isUnavailable
          ? 'border-[#0B5552]/35 bg-[#DDF8F2] text-[#073B3A]'
          : 'border-[#D9435F]/40 bg-[#FFF1F3] text-[#881337]'
      }`}
    >
      <div className="flex items-start gap-3">
        {isRateLimit || isUnavailable ? (
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#087F80]" />
        ) : (
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#D9435F]" />
        )}
        <div className="flex-1">
          <p className="text-sm font-semibold text-[#172C2B]">{heading}</p>
          <p className="mt-1 text-sm opacity-95">{message}</p>
          {retryAfter ? (
            <p className="mt-1 text-xs font-medium opacity-85">
              Please wait approximately {retryAfter} seconds before retrying.
            </p>
          ) : null}
          {onRetry ? (
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 rounded-lg bg-[#087F80] px-3 py-1.5 text-xs font-semibold text-[#FFFFFF] hover:bg-[#073B3A]"
            >
              Try again
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );
}

export const ErrorState = ErrorBanner;

export function SuccessBanner({ message }: { message: string }) {
  return (
    <div
      role="status"
      className="flex items-start gap-2.5 rounded-2xl border border-[#12B8AE]/45 bg-[#DDF8F2] p-3.5 text-sm text-[#073B3A]"
    >
      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#087F80]" />
      <span>{message}</span>
    </div>
  );
}

export function InfoCallout({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex items-start gap-2.5 rounded-2xl border border-[#12B8AE]/35 bg-[#DDF8F2]/75 p-3.5 text-sm text-[#172C2B]">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#087F80]" />
      <div>
        <p className="font-semibold text-[#073B3A]">{title}</p>
        <div className="mt-0.5 text-[#6F8582]">{children}</div>
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-dashed border-[#C9E4DE] bg-[#FFFFFF]/80 p-8 text-center">
      <p className="text-base font-semibold text-[#172C2B]">{title}</p>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-[#6F8582]">{description}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function ConfirmationDialog({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#073B3A]/60 p-4 backdrop-blur-xs">
      <GlassPanel elevated className="w-full max-w-md p-6">
        <h3 className="text-lg font-bold text-[#172C2B]">{title}</h3>
        <p className="mt-2 text-sm text-[#6F8582]">{description}</p>
        <div className="mt-6 flex justify-end gap-2">
          <GlowButton variant="ghost" type="button" onClick={onCancel}>
            Cancel
          </GlowButton>
          <GlowButton variant="primary" type="button" onClick={onConfirm}>
            {confirmLabel}
          </GlowButton>
        </div>
      </GlassPanel>
    </div>
  );
}
