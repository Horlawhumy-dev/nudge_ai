import type { NudgeNotification } from '@/features/notifications/types';

/** Where tapping a push goes, from the `data` the server attached (kind, task_id, habit_id). */
export function hrefForPush(
  data: Record<string, unknown> | undefined
): NonNullable<NudgeNotification['href']> {
  if (!data) return '/home';
  if (data.task_id || data.kind === 'reminder') return '/tasks';
  if (data.kind === 'streak') return '/streak';
  if (data.kind === 'insight') return '/progress';
  if (data.habit_id || data.kind === 'nudge') return '/habits';
  return '/home';
}
