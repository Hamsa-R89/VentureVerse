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

/** Backward-compatible alias styled in the dark futuristic GlassPanel design system. */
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
      'bg-[#8B7CFF] text-[#0B1020] hover:bg-[#9D90FF] shadow-[0_0_24px_rgba(139,124,255,0.28)]',
    secondary:
      'bg-[#37D6C0]/15 text-[#37D6C0] border border-[#37D6C0]/35 hover:bg-[#37D6C0]/25',
    ghost:
      'bg-white/5 text-[#F5F7FF] border border-white/15 hover:bg-white/10',
    danger:
      'bg-[#FF647C]/15 text-[#FF647C] border border-[#FF647C]/35 hover:bg-[#FF647C]/25',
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
    slate: 'bg-slate-800/80 text-[#9BA9C2] border-slate-700/80',
    indigo: 'bg-[#8B7CFF]/15 text-[#C4B5FD] border-[#8B7CFF]/35',
    teal: 'bg-[#37D6C0]/15 text-[#37D6C0] border-[#37D6C0]/35',
    emerald: 'bg-[#39D9A5]/15 text-[#39D9A5] border-[#39D9A5]/35',
    amber: 'bg-[#F6B94B]/15 text-[#F6B94B] border-[#F6B94B]/35',
    rose: 'bg-[#FF647C]/15 text-[#FF647C] border-[#FF647C]/35',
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
    online: 'bg-[#39D9A5] shadow-[0_0_8px_#39D9A5]',
    active: 'bg-[#8B7CFF] shadow-[0_0_8px_#8B7CFF]',
    warning: 'bg-[#F6B94B] shadow-[0_0_8px_#F6B94B]',
    critical: 'bg-[#FF647C] shadow-[0_0_8px_#FF647C]',
    locked: 'bg-slate-500',
  };
  return (
    <span className="inline-flex items-center gap-2 text-xs font-medium text-[#9BA9C2]">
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
    primary: 'bg-gradient-to-r from-[#8B7CFF] to-[#A78BFA]',
    teal: 'bg-gradient-to-r from-[#37D6C0] to-[#39D9A5]',
    positive: 'bg-[#39D9A5]',
    warning: 'bg-[#F6B94B]',
  };
  return (
    <div>
      {label ? (
        <div className="mb-1.5 flex items-center justify-between text-xs">
          <span className="text-[#9BA9C2]">{label}</span>
          <span className="font-semibold text-[#F5F7FF] tabular-nums">{pct.toFixed(0)}%</span>
        </div>
      ) : null}
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800/90">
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
      ? 'text-[#39D9A5]'
      : tone === 'warning'
        ? 'text-[#F6B94B]'
        : tone === 'danger'
          ? 'text-[#FF647C]'
          : 'text-[#F5F7FF]';

  return (
    <div className="vv-glass rounded-2xl p-4 transition-colors hover:border-[#8B7CFF]/35">
      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#9BA9C2]">{label}</p>
      <p className={`mt-1.5 text-xl font-bold tabular-nums ${valueTone}`}>{value}</p>
      {subtext ? <p className="mt-1 text-xs text-[#9BA9C2]">{subtext}</p> : null}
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
          <h2 className="text-base font-semibold text-[#F5F7FF]">{title}</h2>
          {subtitle ? <p className="mt-0.5 text-xs text-[#9BA9C2]">{subtitle}</p> : null}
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
      className="vv-glass flex flex-col items-center justify-center rounded-2xl py-16 text-[#9BA9C2]"
    >
      <Loader2 className="h-7 w-7 animate-spin text-[#8B7CFF]" />
      <p className="mt-3 text-sm font-medium text-[#F5F7FF]">{label}</p>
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
          ? 'border-[#F6B94B]/40 bg-[#F6B94B]/10 text-[#FDE68A]'
          : 'border-[#FF647C]/40 bg-[#FF647C]/10 text-[#FECDD3]'
      }`}
    >
      <div className="flex items-start gap-3">
        {isRateLimit || isUnavailable ? (
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#F6B94B]" />
        ) : (
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#FF647C]" />
        )}
        <div className="flex-1">
          <p className="text-sm font-semibold text-[#F5F7FF]">{heading}</p>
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
              className="mt-3 rounded-lg bg-white/10 px-3 py-1.5 text-xs font-semibold text-[#F5F7FF] ring-1 ring-white/20 hover:bg-white/15"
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
      className="flex items-start gap-2.5 rounded-2xl border border-[#39D9A5]/35 bg-[#39D9A5]/10 p-3.5 text-sm text-[#A7F3D0]"
    >
      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#39D9A5]" />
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
    <div className="flex items-start gap-2.5 rounded-2xl border border-[#8B7CFF]/30 bg-[#8B7CFF]/10 p-3.5 text-sm text-[#E0E7FF]">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#A78BFA]" />
      <div>
        <p className="font-semibold text-[#F5F7FF]">{title}</p>
        <div className="mt-0.5 text-[#9BA9C2]">{children}</div>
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
    <div className="rounded-2xl border border-dashed border-slate-700 bg-[#111A2E]/60 p-8 text-center">
      <p className="text-base font-semibold text-[#F5F7FF]">{title}</p>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-[#9BA9C2]">{description}</p>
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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs">
      <GlassPanel elevated className="w-full max-w-md p-6">
        <h3 className="text-lg font-bold text-[#F5F7FF]">{title}</h3>
        <p className="mt-2 text-sm text-[#9BA9C2]">{description}</p>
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
