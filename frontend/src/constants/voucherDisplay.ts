import type { Category, VoucherDisplay, VoucherOut, VoucherTheme } from '../types/domain';

interface VoucherUiMetadata {
  tag: string;
  headline: string;
  subline: string;
  subtitle: string;
  cta_label: string;
  theme: VoucherTheme;
}

const CATEGORY_VOUCHER_THEME: Record<Category, VoucherTheme> = {
  'Food & Drink': 'pink',
  'Groceries & Market': 'pink',
  Transport: 'blue',
  Shopping: 'amber',
  'Entertainment & Outdoor': 'purple',
  'Bills & Utilities': 'blue',
  'Housing & Rent': 'purple',
  'Health & Education': 'purple',
  'Personal transfer': 'blue',
  Other: 'blue',
};

const SEED_VOUCHER_META: Record<string, VoucherUiMetadata> = {
  VCH_FOOD_01: {
    tag: 'FOOD & DRINK',
    headline: '20% Off Rice Meals',
    subline: 'Up to 20,000đ, weekdays',
    subtitle: 'Com Tam 99 · Valid until 2026-12-31',
    cta_label: 'Claim now',
    theme: 'pink',
  },
  VCH_FOOD_02: {
    tag: 'FOOD & DRINK',
    headline: 'Buy 1 Get 1 Milk Tea',
    subline: 'Second cup free, afternoons',
    subtitle: 'Tra Sua Bobo · Valid until 2026-12-31',
    cta_label: 'Claim now',
    theme: 'amber',
  },
  VCH_GROC_01: {
    tag: 'GROCERIES',
    headline: '50K Off Groceries',
    subline: 'Orders from 400,000đ',
    subtitle: 'Sieu Thi An Phat · Valid until 2026-12-31',
    cta_label: 'Save voucher',
    theme: 'pink',
  },
  VCH_TRAN_01: {
    tag: 'DAILY COMMUTE',
    headline: '30% Off Xanh Taxi',
    subline: 'Up to 30,000đ per ride',
    subtitle: 'Xanh Taxi · Valid until 2026-12-31',
    cta_label: 'Apply deal',
    theme: 'blue',
  },
  VCH_SHOP_01: {
    tag: 'ONLINE SHOPPING',
    headline: '100K Off Shopping',
    subline: 'Orders from 500,000đ',
    subtitle: 'Mua Sam Online Vui · Valid until 2026-12-31',
    cta_label: 'Save voucher',
    theme: 'amber',
  },
  VCH_SHOP_02: {
    tag: 'FASHION',
    headline: '15% Off One Item',
    subline: 'In-store & QR checkout',
    subtitle: 'Thoi Trang My Anh · Valid until 2026-12-31',
    cta_label: 'Save voucher',
    theme: 'amber',
  },
  VCH_ENTE_01: {
    tag: 'MOVIE NIGHT',
    headline: '2-for-1 Cinema',
    subline: 'Tuesdays only',
    subtitle: 'Cine Star Cinema · Valid until 2026-12-31',
    cta_label: 'Book now',
    theme: 'purple',
  },
  VCH_ENTE_02: {
    tag: 'ENTERTAINMENT',
    headline: '20% Off Karaoke',
    subline: 'Monday to Thursday',
    subtitle: 'Karaoke Vui Ve · Valid until 2026-12-31',
    cta_label: 'Book now',
    theme: 'purple',
  },
};

/**
 * Enrich minimal backend VoucherOut ({ voucher_id, title, category, why }) with
 * safe UI theme and badge metadata so Deals and Finance cards never fail on live data.
 */
export function toVoucherDisplay(voucher: VoucherOut): VoucherDisplay {
  const known = SEED_VOUCHER_META[voucher.voucher_id];
  const fallbackTheme = CATEGORY_VOUCHER_THEME[voucher.category] ?? 'pink';

  let why = '';
  if (typeof voucher.why === 'string') {
    why = voucher.why;
  }

  if (known) {
    return {
      ...voucher,
      why,
      tag: known.tag,
      headline: known.headline,
      subline: known.subline,
      subtitle: known.subtitle,
      cta_label: known.cta_label,
      theme: known.theme,
    };
  }

  return {
    ...voucher,
    why,
    tag: voucher.category.toUpperCase(),
    headline: voucher.title,
    subline: voucher.category,
    subtitle: 'Eligible MoMo partner offer',
    cta_label: 'Save',
    theme: fallbackTheme,
  };
}
