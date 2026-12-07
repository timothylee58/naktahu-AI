'use client';

import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  CalendarClock,
  ClipboardCheck,
  FileSignature,
  FileText,
  FlaskConical,
  GraduationCap,
  HeartPulse,
  Home,
  Landmark,
  LifeBuoy,
  Lock,
  Plane,
  Search,
  ShieldAlert,
  Sparkles,
  type LucideIcon,
} from 'lucide-react';

import { Badge } from '@/components/ui/badge';
import { Card, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { useI18n } from '@/lib/i18n';
import { createClient } from '@/lib/supabase/client';
import { fetchWithAuth } from '@/lib/auth-headers';
import { API_BASE } from '@/lib/api-base';
import { creditCostLabel, filterAgents, type CategoryFilter } from '@/lib/agent-hub';
import {
  AGENT_CATEGORIES,
  WIRED_AGENTS,
  agentCategoryKey,
  agentDescKey,
  agentPlanKey,
  agentTitleKey,
  type AgentPlanKey,
} from '@/lib/agents';

interface BackendAgentInfo {
  plan_required: string;
  accessible: boolean;
  credit_cost: number;
}

/** Per-agent icon + accent tile. Slugs match lib/agents.ts / the API registry. */
const AGENT_VISUALS: Record<string, { icon: LucideIcon; tile: string }> = {
  'compliance-drafter': {
    icon: FileText,
    tile: 'bg-nk-official/10 text-nk-official-dim dark:bg-nk-official/15 dark:text-nk-official',
  },
  'study-agent': {
    icon: GraduationCap,
    tile: 'bg-violet-50 text-violet-600 dark:bg-violet-500/15 dark:text-violet-300',
  },
  'immigration-navigator': {
    icon: Plane,
    tile: 'bg-sky-50 text-sky-600 dark:bg-sky-500/15 dark:text-sky-300',
  },
  'health-triage': {
    icon: HeartPulse,
    tile: 'bg-rose-50 text-rose-600 dark:bg-rose-500/15 dark:text-rose-300',
  },
  'grant-finder': {
    icon: Landmark,
    tile: 'bg-emerald-50 text-emerald-600 dark:bg-emerald-500/15 dark:text-emerald-300',
  },
  'research-synthesiser': {
    icon: FlaskConical,
    tile: 'bg-amber-50 text-amber-600 dark:bg-amber-500/15 dark:text-amber-300',
  },
  'retrenchment-navigator': {
    icon: LifeBuoy,
    tile: 'bg-teal-50 text-teal-600 dark:bg-teal-500/15 dark:text-teal-300',
  },
  'property-concierge': {
    icon: Home,
    tile: 'bg-lime-50 text-lime-600 dark:bg-lime-500/15 dark:text-lime-300',
  },
  'sme-compliance-navigator': {
    icon: ClipboardCheck,
    tile: 'bg-indigo-50 text-indigo-600 dark:bg-indigo-500/15 dark:text-indigo-300',
  },
  'grant-draft-generator': {
    icon: FileSignature,
    tile: 'bg-cyan-50 text-cyan-600 dark:bg-cyan-500/15 dark:text-cyan-300',
  },
  'scam-check': {
    icon: ShieldAlert,
    tile: 'bg-red-50 text-red-600 dark:bg-red-500/15 dark:text-red-300',
  },
  'deadline-monitor': {
    icon: CalendarClock,
    tile: 'bg-orange-50 text-orange-600 dark:bg-orange-500/15 dark:text-orange-300',
  },
};

const PLAN_BADGE_VARIANT: Record<AgentPlanKey, 'secondary' | 'default' | 'success'> = {
  free: 'success',
  pro: 'secondary',
  student: 'default',
  business: 'default',
};

const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.07, delayChildren: 0.1 } },
};

const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.45, ease: 'easeOut' as const } },
};

export function AgentsHub() {
  const { t } = useI18n();
  const supabase = useMemo(() => createClient(), []);
  // Keyed by the agent's real backend name (see WiredAgent.backendName) —
  // GET /api/v1/agents computes `accessible` server-side from the actual
  // signed-in user's plan via plan_satisfies(), not a frontend guess.
  const [backendAgents, setBackendAgents] = useState<Record<string, BackendAgentInfo> | null>(null);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<CategoryFilter>('all');
  const visibleAgents = useMemo(
    () => filterAgents(WIRED_AGENTS, { query, category, t }),
    [query, category, t],
  );

  useEffect(() => {
    let active = true;
    fetchWithAuth(supabase, `${API_BASE}/api/v1/agents`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data: Array<{ name: string; plan_required: string; accessible: boolean; credit_cost: number }> | null) => {
        if (!active || !data) return;
        const map: Record<string, BackendAgentInfo> = {};
        for (const a of data) {
          map[a.name] = {
            plan_required: a.plan_required,
            accessible: a.accessible,
            credit_cost: a.credit_cost,
          };
        }
        setBackendAgents(map);
      })
      .catch(() => {
        /* Fall back to the frontend's static planKey/badge below — this
         * endpoint failing shouldn't block browsing the hub. */
      });
    return () => {
      active = false;
    };
  }, [supabase]);

  return (
    <>
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-14 w-full">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: 'easeOut' }}
          className="mb-10 flex flex-col items-start gap-4"
        >
          <span className="inline-flex items-center gap-2 rounded-full border border-nk-official/30 px-4 py-1.5 text-xs font-semibold uppercase tracking-widest text-nk-official-dim dark:text-nk-official locale-nowrap">
            <Sparkles className="h-3.5 w-3.5" aria-hidden />
            {t('agents.hub.title')}
          </span>
          <h2 className="font-display max-w-2xl text-3xl font-bold leading-tight tracking-tight sm:text-4xl locale-text-balance">
            {t('agents.hub.subtitle')}
          </h2>
          <p className="max-w-2xl text-sm text-zinc-500 dark:text-zinc-400">
            {t('agents.hub.credits_explainer')}
          </p>
        </motion.div>

        <div className="mb-6 flex flex-col gap-3">
          <div className="relative max-w-md">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400"
              aria-hidden
            />
            <Input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t('agents.hub.search_placeholder')}
              aria-label={t('agents.hub.search_label')}
              className="pl-9"
            />
          </div>
          <div role="group" aria-label={t('agents.hub.filter_label')} className="flex flex-wrap gap-2">
            {(['all', ...AGENT_CATEGORIES] as CategoryFilter[]).map((c) => {
              const active = category === c;
              return (
                <button
                  key={c}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setCategory(c)}
                  className={`rounded-full border px-3 py-1 text-xs font-semibold transition-colors locale-nowrap ${
                    active
                      ? 'border-nk-official bg-nk-official text-white'
                      : 'border-zinc-200 text-zinc-600 hover:border-zinc-300 dark:border-white/10 dark:text-zinc-300 dark:hover:border-white/20'
                  }`}
                >
                  {c === 'all' ? t('agents.category.all') : t(agentCategoryKey(c))}
                </button>
              );
            })}
          </div>
          <p role="status" aria-live="polite" className="text-xs text-zinc-500 dark:text-zinc-400">
            {t('agents.hub.result_count').replace('{n}', String(visibleAgents.length))}
          </p>
        </div>

        {visibleAgents.length === 0 && (
          <p className="rounded-2xl border border-dashed border-zinc-300 p-8 text-center text-sm text-zinc-500 dark:border-white/15 dark:text-zinc-400">
            {t('agents.hub.empty')}
          </p>
        )}

        <motion.div
          variants={container}
          initial="hidden"
          animate="show"
          className="grid gap-4 sm:grid-cols-2"
        >
          {visibleAgents.map((agent) => {
            const visual = AGENT_VISUALS[agent.slug] ?? {
              icon: Sparkles,
              tile: 'bg-zinc-100 text-zinc-600 dark:bg-white/10 dark:text-zinc-300',
            };
            const Icon = visual.icon;
            const backendInfo = backendAgents?.[agent.backendName ?? agent.slug];
            // Until the fetch resolves, fall back to the static planKey so
            // the grid doesn't flash empty/wrong badges — but never assume
            // accessible=true before the real check comes back.
            const planLabel = backendInfo
              ? t(agentPlanKey((backendInfo.plan_required as AgentPlanKey) || agent.planKey))
              : t(agentPlanKey(agent.planKey));
            const locked = backendInfo ? !backendInfo.accessible : false;
            const cost = backendInfo ? creditCostLabel(backendInfo.credit_cost) : null;

            const cardInner = (
              <Card
                className={`h-full border-zinc-200 transition-shadow dark:border-white/10 dark:bg-white/5 dark:text-white ${
                  locked
                    ? 'opacity-70 hover:opacity-100'
                    : 'hover:shadow-md dark:hover:border-white/20'
                }`}
              >
                <CardHeader className="h-full gap-3 space-y-0">
                  <div className="flex items-start justify-between gap-3">
                    <div
                      className={`flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-xl ${visual.tile}`}
                    >
                      <Icon className="h-5 w-5" aria-hidden />
                    </div>
                    <div className="flex items-center gap-1.5">
                      {agent.badgeKey ? (
                        <Badge>{t(`agents.badge.${agent.badgeKey}`)}</Badge>
                      ) : null}
                      <Badge variant={PLAN_BADGE_VARIANT[agent.planKey]}>{planLabel}</Badge>
                      {locked && <Lock className="h-3.5 w-3.5 text-zinc-400 flex-shrink-0" aria-hidden />}
                    </div>
                  </div>
                  <CardTitle className="text-base">{t(agentTitleKey(agent.slug))}</CardTitle>
                  <CardDescription className="leading-relaxed dark:text-zinc-400">
                    {t(agentDescKey(agent.slug))}
                  </CardDescription>
                  {cost && (
                    <span className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
                      {t(cost.key).replace('{n}', String(cost.count))}
                    </span>
                  )}
                  {locked ? (
                    <span className="mt-auto inline-flex items-center gap-1 pt-1 text-sm font-semibold text-nk-official-dim dark:text-nk-official locale-nowrap">
                      {t('agents.hub.upgrade_cta')}
                    </span>
                  ) : (
                    <span className="mt-auto inline-flex items-center gap-1 pt-1 text-sm font-semibold text-nk-official-dim dark:text-nk-official locale-nowrap">
                      {t('agents.hub.open')}
                      <ArrowRight
                        className="h-4 w-4 transition-transform group-hover:translate-x-1"
                        aria-hidden
                      />
                    </span>
                  )}
                </CardHeader>
              </Card>
            );

            return (
              <motion.div key={agent.slug} variants={item} whileHover={{ y: -4 }}>
                <Link href={locked ? '/pricing' : agent.href} className="group block h-full">
                  {cardInner}
                </Link>
              </motion.div>
            );
          })}
        </motion.div>
      </div>
    </>
  );
}
