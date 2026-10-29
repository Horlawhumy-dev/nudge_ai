import { Platform } from 'react-native';

import { api } from '../client';

export type FeedbackCategory = 'bug' | 'idea' | 'praise' | 'other' | 'rating';

export type ApiSubscription = {
  plan: 'free' | 'pro';
  period: 'monthly' | 'yearly' | null;
  status: string;
};

export const accountApi = {
  async sendFeedback(body: {
    category: FeedbackCategory;
    message?: string;
    stars?: number;
    appVersion?: string;
  }) {
    await api.post('/feedback', {
      category: body.category,
      message: body.message,
      stars: body.stars,
      app_version: body.appVersion,
      platform: Platform.OS === 'ios' || Platform.OS === 'android' ? Platform.OS : 'web',
    });
  },

  /** Everything the account holds, laid out as a branded PDF (raw bytes). */
  async exportPdf() {
    const { data } = await api.get<ArrayBuffer>('/account/export', {
      params: { format: 'pdf' },
      responseType: 'arraybuffer',
      timeout: 60_000,
    });
    return new Uint8Array(data);
  },

  async changePlan(plan: 'free' | 'pro', period: 'monthly' | 'yearly') {
    const { data } = await api.put<ApiSubscription>('/subscription', { plan, period });
    return data;
  },
};
