# Firebase push notifications

Nudge sends push through **Firebase Cloud Messaging (FCM)** when the phone registered a Firebase
token, and through Expo's push service when it registered an Expo token. A build made without the
Firebase files keeps using Expo, so nothing breaks while Firebase isn't set up.

```
worker / API ──► notification_service.deliver
                   ├─ devices with provider "fcm"  ──► app/infra/fcm.py  ──► FCM HTTP v1 ──► phone
                   └─ devices with provider "expo" ──► app/infra/push.py ──► Expo         ──► phone
```

## One-time setup

1. **Firebase console**: create a project, then add an **Android app** (package `app.nudgeai.mobile`)
   and an **iOS app** (bundle id `app.nudgeai.mobile`).
2. **Mobile config files**: download `google-services.json` and `GoogleService-Info.plist` into
   `nudgeai_mobile/firebase/` (git-ignored). On EAS, upload them as *file* environment variables named
   `GOOGLE_SERVICES_JSON` and `GOOGLE_SERVICES_PLIST` instead. `app.config.js` turns Firebase on only when
   these files exist.
3. **iOS only**: in Firebase → Project settings → Cloud Messaging, upload an **APNs authentication key**
   (a `.p8` from the Apple developer account). Without it iOS tokens can't receive pushes.
4. **Backend credentials**: Firebase → Project settings → Service accounts → *Generate new private key*.
   Save it outside git (for example `nudgeai_backend/firebase-service-account.json`, already ignored) and set
   `FIREBASE_CREDENTIALS_FILE=` to its path in `nudgeai_backend/.env` (or paste the JSON into
   `FIREBASE_CREDENTIALS_JSON`).
5. **Migrate**: `make db-migrate` in `nudgeai_backend` (adds `devices.provider`, migration 0014).
6. **Build a development build** (`npx expo run:android|ios` or `eas build --profile development`).
   Firebase's native code isn't in Expo Go.

## Checking it works

Settings → Notifications → **Send a test notification** registers this phone and asks the server to push
to it (`POST /devices/test`). The toast says how many phones were found and whether the push service
accepted the message. A phone whose token Firebase reports as dead (app uninstalled) is switched off
automatically.

## How the pieces fit

| Piece | Where |
|---|---|
| Choose the token (Firebase, else Expo) and register it | `nudgeai_mobile/src/services/push.ts`, `firebasePush.ts` |
| Token refresh, notice while the app is open, open the right screen on tap | `src/hooks/usePushEvents.ts`, `src/services/pushRoute.ts` |
| Build-time switch | `nudgeai_mobile/app.config.js` |
| Register a device with its provider | `POST /devices` (`provider: "expo" \| "fcm"`) |
| FCM transport (service-account OAuth, HTTP v1, dead-token detection) | `nudgeai_backend/app/infra/fcm.py` |
| Split delivery by provider | `app/services/notification_service.py` |
| Test push | `POST /devices/test` |

Message contents: the notification title and body, plus `data` (`kind`, `nudge_id`, `habit_id`,
`task_id`, all strings) that the app uses to open the right screen. Streak and task reminders are sent
high priority.

## Limits

- With the app **open**, Firebase doesn't draw a notification; the app shows an in-app notice and refreshes
  the inbox instead.
- Quiet hours, daily limits and the user's push switch are applied before anything is sent, the same as
  for Expo.
- Not verified against a real Firebase project yet: the transport is tested against a faked Google
  endpoint, and the app code has no device test.
