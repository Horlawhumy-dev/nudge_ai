import { useRouter } from 'expo-router';
import { useEffect } from 'react';

import { DEMO_MODE } from '@/constants/env';
import { onFirebaseMessage, onFirebaseOpen, onFirebaseTokenRefresh } from '@/services/firebasePush';
import { registerDevice } from '@/services/push';
import { hrefForPush } from '@/services/pushRoute';
import { useNotificationsStore } from '@/store/useNotificationsStore';
import { toast } from '@/store/useToastStore';

/**
 * Wires Firebase push to the app while signed in: keep the server's copy of this phone's token
 * current, show a notice (and refresh the inbox) when one arrives with the app open, and open the
 * right screen when the person taps one.
 */
export function usePushEvents(): void {
  const router = useRouter();
  const refresh = useNotificationsStore((s) => s.refresh);

  useEffect(() => {
    if (DEMO_MODE) return;
    const stops = [
      onFirebaseTokenRefresh(() => void registerDevice().catch(() => undefined)),
      onFirebaseMessage((title, body, data) => {
        toast.show(body ? `${title}: ${body}` : title, {
          action: { label: 'Open', onPress: () => router.navigate(hrefForPush(data)) },
        });
        void refresh().catch(() => undefined);
      }),
      onFirebaseOpen((data) => {
        void refresh().catch(() => undefined);
        router.navigate(hrefForPush(data));
      }),
    ];
    return () => stops.forEach((stop) => stop());
  }, [router, refresh]);
}
