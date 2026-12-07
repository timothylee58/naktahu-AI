import type { WiredAgent, AgentCategory } from '@/lib/agents';
import { agentDescKey, agentTitleKey } from '@/lib/agents';

export type CategoryFilter = AgentCategory | 'all';

export interface AgentFilterOptions {
  query: string;
  category: CategoryFilter;
  t: (key: string) => string;
}

/** Filters on the already-translated title + description so a BM-locale user
 * searching "cukai" or a ZH-locale user searching "福利" matches what they
 * actually see on the card, not the English slug. */
export function filterAgents(agents: WiredAgent[], { query, category, t }: AgentFilterOptions): WiredAgent[] {
  const needle = query.trim().toLowerCase();
  return agents.filter((agent) => {
    if (category !== 'all' && agent.category !== category) return false;
    if (!needle) return true;
    const haystack = `${t(agentTitleKey(agent.slug))} ${t(agentDescKey(agent.slug))}`.toLowerCase();
    return haystack.includes(needle);
  });
}

/** Cost label key + interpolation count, driven by the backend's real
 * credit_cost (GET /api/v1/agents) — never a frontend guess. */
export function creditCostLabel(cost: number): { key: string; count: number } {
  if (cost <= 0) return { key: 'agents.hub.credit_free', count: 0 };
  if (cost === 1) return { key: 'agents.hub.credit_one', count: 1 };
  return { key: 'agents.hub.credit_other', count: cost };
}
