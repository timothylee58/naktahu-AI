import { describe, expect, it } from 'vitest';

import { creditCostLabel, filterAgents } from '@/lib/agent-hub';
import { WIRED_AGENTS } from '@/lib/agents';

// Identity-ish translator: title/desc keys resolve to controlled strings so
// the assertions don't depend on the real i18n dictionaries.
const TEXT: Record<string, string> = {
  'agents.scam-check.title': 'Scam Check',
  'agents.scam-check.desc': 'Check an SMS against official domains',
  'agents.deadline-monitor.title': 'Deadline Monitor',
  'agents.deadline-monitor.desc': 'Regulatory deadline calendar',
};
const t = (key: string) => TEXT[key] ?? '';

describe('filterAgents', () => {
  it('returns every agent for an empty query and the all category', () => {
    expect(filterAgents(WIRED_AGENTS, { query: '  ', category: 'all', t })).toHaveLength(WIRED_AGENTS.length);
  });

  it('filters by category', () => {
    const civic = filterAgents(WIRED_AGENTS, { query: '', category: 'civic', t });
    expect(civic.map((a) => a.slug)).toEqual(expect.arrayContaining(['scam-check', 'welfare-eligibility']));
    expect(civic.every((a) => a.category === 'civic')).toBe(true);
  });

  it('matches the translated title or description, case-insensitively', () => {
    expect(filterAgents(WIRED_AGENTS, { query: 'SMS', category: 'all', t }).map((a) => a.slug)).toEqual(['scam-check']);
    expect(filterAgents(WIRED_AGENTS, { query: 'deadline', category: 'all', t }).map((a) => a.slug)).toEqual([
      'deadline-monitor',
    ]);
  });

  it('combines query and category with AND', () => {
    expect(filterAgents(WIRED_AGENTS, { query: 'scam', category: 'business', t })).toEqual([]);
  });
});

describe('creditCostLabel', () => {
  it('maps cost to free / singular / plural keys', () => {
    expect(creditCostLabel(0)).toEqual({ key: 'agents.hub.credit_free', count: 0 });
    expect(creditCostLabel(1)).toEqual({ key: 'agents.hub.credit_one', count: 1 });
    expect(creditCostLabel(3)).toEqual({ key: 'agents.hub.credit_other', count: 3 });
  });
});

describe('WIRED_AGENTS registry', () => {
  it('has unique slugs and maps scam-check to its backend agent', () => {
    const slugs = WIRED_AGENTS.map((a) => a.slug);
    expect(new Set(slugs).size).toBe(slugs.length);
    expect(WIRED_AGENTS.find((a) => a.slug === 'scam-check')?.backendName).toBe('scam-check-agent');
  });
});
