import { mediaUrl } from '../media';

describe('mediaUrl', () => {
  const api = 'https://x.ngrok-free.app/api/v1';

  it('points a path on the server at the server', () => {
    expect(mediaUrl('/media/avatars/a.jpg', api)).toBe(
      'https://x.ngrok-free.app/media/avatars/a.jpg'
    );
  });

  it('leaves full addresses and empty values alone', () => {
    expect(mediaUrl('https://res.cloudinary.com/c/a.jpg', api)).toBe(
      'https://res.cloudinary.com/c/a.jpg'
    );
    expect(mediaUrl(null, api)).toBeUndefined();
    expect(mediaUrl('', api)).toBeUndefined();
  });
});
