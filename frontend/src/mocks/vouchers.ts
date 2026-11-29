import type { VoucherOut } from '../types/domain';

/**
 * Matches data/seed/vouchers.json (same IDs, titles, and categories).
 */
export const MOCK_VOUCHERS: VoucherOut[] = [
  {
    voucher_id: 'VCH_FOOD_01',
    title: '20% off rice meals at Com Tam 99',
    category: 'Food & Drink',
  },
  {
    voucher_id: 'VCH_FOOD_02',
    title: 'Buy 1 get 1 milk tea at Tra Sua Bobo',
    category: 'Food & Drink',
  },
  {
    voucher_id: 'VCH_GROC_01',
    title: '50,000d off at Sieu Thi An Phat',
    category: 'Groceries & Market',
  },
  {
    voucher_id: 'VCH_TRAN_01',
    title: '30% off Xanh Taxi rides',
    category: 'Transport',
  },
  {
    voucher_id: 'VCH_SHOP_01',
    title: '100,000d off at Mua Sam Online Vui',
    category: 'Shopping',
  },
  {
    voucher_id: 'VCH_SHOP_02',
    title: '15% off at Thoi Trang My Anh',
    category: 'Shopping',
  },
  {
    voucher_id: 'VCH_ENTE_01',
    title: '2-for-1 tickets at Cine Star Cinema',
    category: 'Entertainment & Outdoor',
  },
  {
    voucher_id: 'VCH_ENTE_02',
    title: '20% off at Karaoke Vui Ve',
    category: 'Entertainment & Outdoor',
  },
];
