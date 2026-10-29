import { API_URL } from '@/constants/env';

/**
 * A photo address the phone can load. When the server keeps pictures on its own disk it returns
 * a path like `/media/avatars/x.jpg`; that only means something on the server's address.
 */
export function mediaUrl(
  url: string | null | undefined,
  apiUrl: string = API_URL
): string | undefined {
  if (!url) return undefined;
  if (!url.startsWith('/')) return url;
  try {
    return new URL(url, apiUrl).toString();
  } catch {
    return undefined;
  }
}
