import { hrefForPush } from '../pushRoute';

describe('hrefForPush', () => {
  it('opens the screen a notification is about', () => {
    expect(hrefForPush({ kind: 'reminder', task_id: 't1' })).toBe('/tasks');
    expect(hrefForPush({ task_id: 't1' })).toBe('/tasks');
    expect(hrefForPush({ kind: 'nudge', habit_id: 'h1' })).toBe('/habits');
    expect(hrefForPush({ kind: 'streak' })).toBe('/streak');
    expect(hrefForPush({ kind: 'insight' })).toBe('/progress');
  });

  it('falls back to Home', () => {
    expect(hrefForPush(undefined)).toBe('/home');
    expect(hrefForPush({ kind: 'system' })).toBe('/home');
  });
});
