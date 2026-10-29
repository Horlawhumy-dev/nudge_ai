import AsyncStorage from '@react-native-async-storage/async-storage';
import { Platform } from 'react-native';

import { devicesApi } from '@/services/api/endpoints/notifications';
import { getFirebaseToken } from '@/services/firebasePush';
import { getPushToken, hasReminderPermission } from '@/services/notifications';

const KEY = 'nudge.pushToken';

/** Firebase when this build has it, otherwise Expo's push service; null when neither can work. */
async function currentToken(): Promise<{ token: string; provider: 'fcm' | 'expo' } | null> {
  // Notification permission first (it also creates the Android channel the pushes use).
  if (!(await hasReminderPermission())) return null;
  const fcm = await getFirebaseToken();
  if (fcm) return { token: fcm, provider: 'fcm' };
  const expo = await getPushToken();
  return expo ? { token: expo, provider: 'expo' } : null;
}

/** Tell the server where to send this phone's notifications. Safe to call on every launch. */
export async function registerDevice(): Promise<void> {
  const found = await currentToken();
  if (!found) return;
  await devicesApi.register(
    found.token,
    Platform.OS === 'ios' ? 'ios' : Platform.OS === 'web' ? 'web' : 'android',
    found.provider
  );
  const old = await AsyncStorage.getItem(KEY);
  if (old && old !== found.token) await devicesApi.unregister(old).catch(() => undefined);
  await AsyncStorage.setItem(KEY, found.token);
}

/** Stop sending to this phone (on sign-out, so the next person to use it gets nothing). */
export async function unregisterDevice(): Promise<void> {
  const token = await AsyncStorage.getItem(KEY);
  if (!token) return;
  await devicesApi.unregister(token);
  await AsyncStorage.removeItem(KEY);
}
