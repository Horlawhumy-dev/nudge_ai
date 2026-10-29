import { useState } from 'react';

import { Avatar } from '@/components/ui';
import { useAuthStore } from '@/store/useAuthStore';

/** The signed-in user's photo, falling back to the bundled avatar if it can't be loaded. */
export function UserAvatar({ size = 48 }: { size?: number }) {
  const uri = useAuthStore((s) => s.user?.avatarUri);
  // A failure belongs to one address; a new photo gets a fresh try.
  const [failedUri, setFailedUri] = useState<string | undefined>();
  return (
    <Avatar
      size={size}
      source={
        uri && uri !== failedUri
          ? { uri, headers: { 'ngrok-skip-browser-warning': '1' } }
          : undefined
      }
      onError={() => setFailedUri(uri)}
    />
  );
}
