import AsyncStorage from '@react-native-async-storage/async-storage';

import { devicesApi } from '@/services/api/endpoints/notifications';
import { getFirebaseToken } from '@/services/firebasePush';
import { getPushToken, hasReminderPermission } from '@/services/notifications';

import { registerDevice, unregisterDevice } from '../push';

jest.mock('@/services/api/endpoints/notifications', () => ({
  devicesApi: { register: jest.fn(), unregister: jest.fn() },
}));
jest.mock('@/services/firebasePush', () => ({ getFirebaseToken: jest.fn() }));
jest.mock('@/services/notifications', () => ({
  getPushToken: jest.fn(),
  hasReminderPermission: jest.fn(),
}));

const register = jest.mocked(devicesApi.register);
const unregister = jest.mocked(devicesApi.unregister);

beforeEach(async () => {
  jest.clearAllMocks();
  await AsyncStorage.clear();
  jest.mocked(hasReminderPermission).mockResolvedValue(true);
  jest.mocked(getFirebaseToken).mockResolvedValue(null);
  jest.mocked(getPushToken).mockResolvedValue(null);
  register.mockResolvedValue(undefined);
  unregister.mockResolvedValue(undefined);
});

describe('registerDevice', () => {
  it('prefers the Firebase token when this build has Firebase', async () => {
    jest.mocked(getFirebaseToken).mockResolvedValue('fcm-token-1234567890');
    jest.mocked(getPushToken).mockResolvedValue('ExponentPushToken[abc]');
    await registerDevice();
    expect(register).toHaveBeenCalledWith('fcm-token-1234567890', expect.any(String), 'fcm');
  });

  it('uses the Expo token when there is no Firebase', async () => {
    jest.mocked(getPushToken).mockResolvedValue('ExponentPushToken[abc]');
    await registerDevice();
    expect(register).toHaveBeenCalledWith('ExponentPushToken[abc]', expect.any(String), 'expo');
  });

  it('registers nothing without permission or a token', async () => {
    jest.mocked(hasReminderPermission).mockResolvedValue(false);
    jest.mocked(getFirebaseToken).mockResolvedValue('fcm-token-1234567890');
    await registerDevice();
    expect(register).not.toHaveBeenCalled();
  });

  it('forgets the old token when it changes, and removes the current one on sign-out', async () => {
    jest.mocked(getFirebaseToken).mockResolvedValueOnce('first-token-1234567890');
    await registerDevice();
    jest.mocked(getFirebaseToken).mockResolvedValueOnce('second-token-1234567890');
    await registerDevice();
    expect(unregister).toHaveBeenCalledWith('first-token-1234567890');
    await unregisterDevice();
    expect(unregister).toHaveBeenLastCalledWith('second-token-1234567890');
  });
});
