import { Linking } from 'react-native';

import { ListRow, Screen, ScreenHeader, SectionCard } from '@/components/ui';
import { ToggleRow } from '@/features/settings/components/ToggleRow';
import { usePreferencesStore, type NotificationKey } from '@/store/usePreferencesStore';
import type { IconName } from '@/components/ui';
import {
  hasReminderPermission,
  remindersAvailable,
  requestReminderPermission,
} from '@/services/notifications';
import { DEMO_MODE } from '@/constants/env';
import { devicesApi } from '@/services/api/endpoints/notifications';
import { registerDevice } from '@/services/push';
import { toast } from '@/store/useToastStore';
import { colors } from '@/theme';

const ITEMS: readonly { key: NotificationKey; title: string; subtitle: string; icon: IconName }[] =
  [
    {
      key: 'push',
      title: 'Push notifications',
      subtitle: 'Habits and task alerts',
      icon: 'notifications-outline',
    },
    {
      key: 'voice',
      title: 'Voice reminders',
      subtitle: 'AI speaks your nudges aloud',
      icon: 'mic-outline',
    },
    {
      key: 'morningSummary',
      title: 'Morning summary',
      subtitle: 'Daily overview when you wake up',
      icon: 'newspaper-outline',
    },
    {
      key: 'weeklyReport',
      title: 'Weekly AI report',
      subtitle: 'Progress summary every Monday',
      icon: 'pulse-outline',
    },
    {
      key: 'streakAlerts',
      title: 'Streak alerts',
      subtitle: 'Notify me when my streak is at risk',
      icon: 'heart-outline',
    },
  ];

export default function NotificationSettings() {
  const notifications = usePreferencesStore((s) => s.notifications);
  const setNotification = usePreferencesStore((s) => s.setNotification);

  /** Turning push on needs OS permission; if it's refused, leave the switch off and say why. */
  const change = async (key: NotificationKey, value: boolean) => {
    if (key === 'push' && value && !remindersAvailable()) {
      toast.show(
        'Reminders aren’t available in this environment. A development build supports them.'
      );
      return;
    }
    if (key === 'push' && value && !(await hasReminderPermission())) {
      if (!(await requestReminderPermission())) {
        toast.error('Notifications are blocked for Nudge.', {
          action: { label: 'Open settings', onPress: () => void Linking.openSettings() },
        });
        return;
      }
    }
    setNotification(key, value);
  };

  /** Register this phone, then ask the server to push to it, to check delivery end to end. */
  const sendTest = async () => {
    try {
      await registerDevice();
      const { devices, accepted } = await devicesApi.sendTest();
      if (devices === 0) {
        toast.error('This phone isn’t registered for push yet. Allow notifications first.');
      } else if (accepted === 0) {
        toast.error('The push service didn’t accept it. Check the server log.');
      } else {
        toast.success('Test sent. It should arrive in a moment.');
      }
    } catch {
      toast.error('Couldn’t reach the server. Check your connection.');
    }
  };

  return (
    <Screen scroll background={colors.background} contentStyle={{ gap: 14, paddingTop: 8 }}>
      <ScreenHeader title="Notification settings" />
      {ITEMS.map((item) => (
        <ToggleRow
          key={item.key}
          title={item.title}
          subtitle={item.subtitle}
          icon={item.icon}
          value={notifications[item.key]}
          onValueChange={(v) => void change(item.key, v)}
        />
      ))}
      {DEMO_MODE ? null : (
        <SectionCard>
          <ListRow
            title="Send a test notification"
            subtitle="Check that push reaches this phone"
            icon="paper-plane-outline"
            onPress={() => void sendTest()}
          />
        </SectionCard>
      )}
    </Screen>
  );
}
