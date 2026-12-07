'use client';

import { useState } from 'react';
import { AlertTriangle, CircleHelp, ShieldAlert, ShieldCheck, type LucideIcon } from 'lucide-react';

import { AgentLoadingSkeleton } from '@/components/agents/AgentLoadingSkeleton';
import { AgentPageHeader } from '@/components/agents/AgentPageHeader';
import { Textarea } from '@/components/ui/textarea';
import { agentTitleKey } from '@/lib/agents';
import { useAgentApi } from '@/lib/hooks/useAgentApi';
import { useI18n } from '@/lib/i18n';

// Mirrors AgentStartRequest.input_text max_length in apps/api/app/routers/agents.py.
const MAX_INPUT_CHARS = 5000;

type Verdict = 'verified_official' | 'impersonation_risk' | 'unverified' | 'no_url_found';

interface DomainCheck {
  url: string;
  domain: string;
  verdict: Verdict;
  matched_institution?: string | null;
  matched_domain?: string | null;
}

interface ScamCheckResult {
  overallVerdict: Verdict;
  checks: DomainCheck[];
  redFlags: string[];
  summary: string;
}

const VERDICT_VISUALS: Record<Verdict, { icon: LucideIcon; tone: string }> = {
  verified_official: {
    icon: ShieldCheck,
    tone: 'border-green-200 bg-green-50 text-green-800 dark:border-green-500/30 dark:bg-green-500/10 dark:text-green-300',
  },
  impersonation_risk: {
    icon: ShieldAlert,
    tone: 'border-red-200 bg-red-50 text-red-800 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300',
  },
  // Amber, not green: "not on our list" is not "safe" — the backend's whole
  // design (check_node.py) hinges on that distinction.
  unverified: {
    icon: AlertTriangle,
    tone: 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300',
  },
  no_url_found: {
    icon: CircleHelp,
    tone: 'border-zinc-200 bg-zinc-50 text-zinc-700 dark:border-white/10 dark:bg-white/5 dark:text-zinc-300',
  },
};

const KNOWN_VERDICTS = Object.keys(VERDICT_VISUALS) as Verdict[];

function toVerdict(value: unknown): Verdict {
  return KNOWN_VERDICTS.includes(value as Verdict) ? (value as Verdict) : 'unverified';
}

function localeToApiLanguage(locale: string): 'bm' | 'en' | 'zh' {
  if (locale === 'ms') return 'bm';
  if (locale === 'zh') return 'zh';
  return 'en';
}

function ScamCheckPage() {
  const { t, locale } = useI18n();
  const { start } = useAgentApi();

  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScamCheckResult | null>(null);

  const canSubmit = inputText.trim().length > 0 && !loading;

  // Unknown red-flag keys fall back to a generic label instead of rendering
  // the raw i18n key if the backend adds a pattern before the UI catches up.
  const redFlagLabel = (flag: string) => {
    const key = `agents.scam-check.flag.${flag}`;
    const resolved = t(key);
    return resolved === key ? t('agents.scam-check.flag.unknown') : resolved;
  };

  const run = async () => {
    if (!canSubmit) return;
    setLoading(true);
    setError(null);
    try {
      const res = await start('scam-check-agent', {
        language: localeToApiLanguage(locale),
        input_text: inputText.trim(),
      });
      setResult({
        overallVerdict: toVerdict(res.overall_verdict),
        checks: Array.isArray(res.checks) ? (res.checks as DomainCheck[]) : [],
        redFlags: Array.isArray(res.text_red_flags) ? (res.text_red_flags as string[]) : [],
        summary: typeof res.summary === 'string' ? res.summary : '',
      });
    } catch (e) {
      setResult(null);
      setError(e instanceof Error ? e.message : t('agents.error.generic'));
    } finally {
      setLoading(false);
    }
  };

  const overall = result ? VERDICT_VISUALS[result.overallVerdict] : null;
  const OverallIcon = overall?.icon;

  return (
    <>
      <AgentPageHeader title={t(agentTitleKey('scam-check'))} badge={t('agents.badge.new')} />
      <div className="mx-auto flex max-w-2xl flex-col gap-4 p-4">
        <p className="text-sm leading-relaxed text-zinc-600 dark:text-zinc-400">{t('agents.scam-check.desc')}</p>
        <p className="rounded-xl border border-amber-100 bg-amber-50 px-3 py-2 text-xs text-amber-700 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300">
          {t('agents.scam-check.limits_note')}
        </p>

        {error && (
          <p
            role="alert"
            className="rounded-xl border border-red-100 bg-red-50 px-3 py-2 text-sm text-red-600 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300"
          >
            {error}
          </p>
        )}

        <section className="flex flex-col gap-3 rounded-2xl border border-zinc-200 bg-white p-4 shadow-[0_2px_16px_rgba(15,23,42,0.06)] dark:border-white/10 dark:bg-white/5">
          <label htmlFor="scam-input" className="text-xs font-semibold uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
            {t('agents.scam-check.field.input')}
          </label>
          <Textarea
            id="scam-input"
            rows={6}
            maxLength={MAX_INPUT_CHARS}
            value={inputText}
            disabled={loading}
            // A verdict only describes the exact text that was checked: any edit
            // drops the stale result (and error) so the banner can never sit next
            // to a different message. The field is locked while a check is in
            // flight for the same reason — the response can't outlive an edit.
            onChange={(e) => {
              setInputText(e.target.value);
              setResult(null);
              setError(null);
            }}
            placeholder={t('agents.scam-check.field.placeholder')}
            aria-describedby="scam-input-hint"
          />
          <div className="flex items-center justify-between gap-3">
            <p id="scam-input-hint" className="text-[11px] text-zinc-400 dark:text-zinc-500">
              {t('agents.scam-check.privacy_note')}
            </p>
            <span className="shrink-0 text-[11px] tabular-nums text-zinc-400 dark:text-zinc-500">
              {inputText.length}/{MAX_INPUT_CHARS}
            </span>
          </div>
          <button
            type="button"
            disabled={!canSubmit}
            onClick={() => void run()}
            className="self-end rounded-xl bg-nk-official px-4 py-2 text-sm font-semibold text-white shadow-sm shadow-blue-900/20 transition-all duration-200 hover:-translate-y-0.5 hover:bg-nk-official-dim hover:shadow-md active:translate-y-0 disabled:opacity-50 disabled:hover:translate-y-0"
          >
            {loading ? t('agents.scam-check.checking') : t('agents.scam-check.submit')}
          </button>
        </section>

        {loading && <AgentLoadingSkeleton message={t('agents.scam-check.checking')} />}

        {!loading && result && overall && OverallIcon && (
          <section aria-live="polite" className="flex flex-col gap-3">
            <div className={`flex items-start gap-3 rounded-2xl border p-4 ${overall.tone}`}>
              <OverallIcon className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
              <div className="flex flex-col gap-1">
                <h2 className="text-sm font-bold">{t(`agents.scam-check.verdict.${result.overallVerdict}`)}</h2>
                <p className="text-xs leading-relaxed opacity-90">
                  {t(`agents.scam-check.verdict.${result.overallVerdict}.hint`)}
                </p>
              </div>
            </div>

            {result.summary && (
              <p className="rounded-2xl border border-zinc-200 bg-white p-4 text-sm leading-relaxed text-zinc-700 dark:border-white/10 dark:bg-white/5 dark:text-zinc-300">
                {result.summary}
              </p>
            )}

            {result.checks.length > 0 && (
              <div className="flex flex-col gap-2 rounded-2xl border border-zinc-200 bg-white p-4 dark:border-white/10 dark:bg-white/5">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
                  {t('agents.scam-check.links_title')}
                </h3>
                <ul className="flex flex-col gap-2">
                  {result.checks.map((check) => {
                    const verdict = toVerdict(check.verdict);
                    const { icon: Icon, tone } = VERDICT_VISUALS[verdict];
                    return (
                      <li key={check.domain} className={`flex items-start gap-2 rounded-xl border p-3 ${tone}`}>
                        <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                        <div className="min-w-0 text-xs">
                          {/* Domain is rendered as text, never as a link: the whole
                              point of this page is to keep users from clicking it. */}
                          <p className="break-all font-semibold">{check.domain}</p>
                          <p className="opacity-90">{t(`agents.scam-check.verdict.${verdict}`)}</p>
                          {check.matched_institution && check.matched_domain && (
                            <p className="mt-0.5 opacity-90">
                              {t('agents.scam-check.matches')
                                .replace('{institution}', check.matched_institution)
                                .replace('{domain}', check.matched_domain)}
                            </p>
                          )}
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}

            {result.redFlags.length > 0 && (
              <div className="flex flex-col gap-2 rounded-2xl border border-zinc-200 bg-white p-4 dark:border-white/10 dark:bg-white/5">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
                  {t('agents.scam-check.flags_title')}
                </h3>
                <ul className="flex list-disc flex-col gap-1 pl-5 text-sm text-zinc-700 dark:text-zinc-300">
                  {result.redFlags.map((flag) => (
                    <li key={flag}>{redFlagLabel(flag)}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        )}
      </div>
    </>
  );
}

export default ScamCheckPage;
