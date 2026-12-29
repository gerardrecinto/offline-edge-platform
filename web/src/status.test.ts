import { expect, test } from 'vitest';
import { status } from './status';

test('a station is silent after ten seconds', () => {
  const now = Date.parse('2026-01-01T00:00:10Z');
  expect(status('2026-01-01T00:00:05Z', now)).toBe('reporting');
  expect(status('2026-01-01T00:00:00Z', now)).toBe('silent');
});
