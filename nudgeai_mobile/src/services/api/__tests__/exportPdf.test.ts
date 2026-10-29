import { api } from '../client';
import { accountApi } from '../endpoints/account';

jest.mock('../client', () => ({ api: { get: jest.fn() } }));

describe('exportPdf', () => {
  it('asks for the PDF format as raw bytes', async () => {
    jest.mocked(api.get).mockResolvedValue({ data: new Uint8Array([37, 80, 68, 70]).buffer });
    const bytes = await accountApi.exportPdf();
    expect(api.get).toHaveBeenCalledWith(
      '/account/export',
      expect.objectContaining({ params: { format: 'pdf' }, responseType: 'arraybuffer' })
    );
    expect(Array.from(bytes)).toEqual([37, 80, 68, 70]);
  });
});
