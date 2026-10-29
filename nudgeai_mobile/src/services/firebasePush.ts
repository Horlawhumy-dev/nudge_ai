import { Platform } from 'react-native';

import { remindersAvailable } from '@/services/notifications';

type Module = typeof import('@react-native-firebase/messaging');
type Loaded = { m: Module; messaging: ReturnType<Module['getMessaging']> };

let cached: Loaded | null | undefined;

/**
 * Firebase Cloud Messaging, loaded on first use. It is null where Firebase can't work (web, Expo
 * Go) or when the app was built without the Firebase config files (see `app.config.js`), so the
 * app then falls back to Expo's push service.
 */
function load(): Loaded | null {
  if (cached !== undefined) return cached;
  if (Platform.OS === 'web' || !remindersAvailable()) return (cached = null);
  try {
    // Lazy on purpose: the native module is missing from builds made without Firebase.
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const m = require('@react-native-firebase/messaging') as Module;
    cached = { m, messaging: m.getMessaging() }; // throws when the default Firebase app isn't set up
  } catch {
    cached = null;
  }
  return cached;
}

export function firebaseAvailable(): boolean {
  return load() !== null;
}

/** This phone's Firebase registration token, or null when Firebase isn't set up here. */
export async function getFirebaseToken(): Promise<string | null> {
  const fb = load();
  if (!fb) return null;
  try {
    // iOS asks here; Android 13+ has already been asked through the notification permission.
    if (Platform.OS === 'ios') {
      const status = await fb.m.requestPermission(fb.messaging);
      if (status === fb.m.AuthorizationStatus.DENIED) return null;
    }
    return await fb.m.getToken(fb.messaging);
  } catch {
    return null;
  }
}

export type PushPayload = { [key: string]: string | object } | undefined;
type Unsubscribe = () => void;
const none: Unsubscribe = () => undefined;

/** Calls back when Firebase hands this phone a new token (they rotate). */
export function onFirebaseTokenRefresh(callback: () => void): Unsubscribe {
  const fb = load();
  return fb ? fb.m.onTokenRefresh(fb.messaging, callback) : none;
}

/** A notification arrived while the app was open (Firebase doesn't draw one then). */
export function onFirebaseMessage(
  callback: (title: string, body: string, data: PushPayload) => void
): Unsubscribe {
  const fb = load();
  if (!fb) return none;
  return fb.m.onMessage(fb.messaging, async (message) => {
    callback(
      message.notification?.title ?? 'Nudge',
      message.notification?.body ?? '',
      message.data
    );
  });
}

/** The person tapped a notification: while the app was in the background, or one that opened it. */
export function onFirebaseOpen(callback: (data: PushPayload) => void): Unsubscribe {
  const fb = load();
  if (!fb) return none;
  void fb.m
    .getInitialNotification(fb.messaging)
    .then((message) => message && callback(message.data))
    .catch(() => undefined);
  return fb.m.onNotificationOpenedApp(fb.messaging, (message) => callback(message.data));
}
