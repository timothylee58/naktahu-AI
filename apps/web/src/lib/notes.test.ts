import { describe, expect, it } from 'vitest';
import { NOTES_PAGE_SIZE, parseTags } from '@/lib/notes';

describe('parseTags', () => {
  it('splits comma-separated tags and caps at 10', () => {
    const tags = parseTags('tax, epf, tax, ' + Array.from({ length: 12 }, (_, i) => `t${i}`).join(', '));
    expect(tags[0]).toBe('tax');
    expect(tags[1]).toBe('epf');
    expect(tags).toHaveLength(10);
  });
});

describe('NOTES_PAGE_SIZE', () => {
  it('matches API default page size', () => {
    expect(NOTES_PAGE_SIZE).toBe(50);
  });
});