import type { Category } from '../types/domain';

export const ALLOWED_CATEGORIES: Category[] = [
  'Food & Drink',
  'Groceries & Market',
  'Transport',
  'Shopping',
  'Entertainment & Outdoor',
  'Bills & Utilities',
  'Housing & Rent',
  'Health & Education',
  'Personal transfer',
  'Other',
];

export const FIXED_COST_CATEGORIES: ReadonlySet<Category> = new Set([
  'Housing & Rent',
  'Bills & Utilities',
  'Health & Education',
]);

export interface CategoryVisualStyle {
  pillBg: string;
  pillText: string;
  iconBg: string;
  barColor: string;
  shortLabel: string;
}

export const CATEGORY_STYLES: Record<Category, CategoryVisualStyle> = {
  'Food & Drink': {
    pillBg: 'bg-[#fdecf6]',
    pillText: 'text-[#ad006c]',
    iconBg: 'bg-[#fff5ec]',
    barColor: '#d90b7f',
    shortLabel: 'Food & Drink',
  },
  'Groceries & Market': {
    pillBg: 'bg-[#ecfdf3]',
    pillText: 'text-[#15803d]',
    iconBg: 'bg-[#ecfdf3]',
    barColor: '#16a34a',
    shortLabel: 'Groceries',
  },
  Transport: {
    pillBg: 'bg-[#ecfeff]',
    pillText: 'text-[#0e7490]',
    iconBg: 'bg-[#0bb442]',
    barColor: '#06b6d4',
    shortLabel: 'Transport',
  },
  Shopping: {
    pillBg: 'bg-[#fff5ea]',
    pillText: 'text-[#d87722]',
    iconBg: 'bg-[#fff5ea]',
    barColor: '#f59e0b',
    shortLabel: 'Shopping',
  },
  'Entertainment & Outdoor': {
    pillBg: 'bg-[#fff1f2]',
    pillText: 'text-[#be123c]',
    iconBg: 'bg-[#fff1f2]',
    barColor: '#fb7185',
    shortLabel: 'Entertainment',
  },
  'Bills & Utilities': {
    pillBg: 'bg-[#eef7ff]',
    pillText: 'text-[#0369a1]',
    iconBg: 'bg-[#eef7ff]',
    barColor: '#0284c7',
    shortLabel: 'Bills & Utilities',
  },
  'Housing & Rent': {
    pillBg: 'bg-[#f4efff]',
    pillText: 'text-[#6d28d9]',
    iconBg: 'bg-[#f4efff]',
    barColor: '#7c3aed',
    shortLabel: 'Housing & Rent',
  },
  'Health & Education': {
    pillBg: 'bg-[#ebf9f7]',
    pillText: 'text-[#0f766e]',
    iconBg: 'bg-[#ebf9f7]',
    barColor: '#0d9488',
    shortLabel: 'Health & Edu',
  },
  'Personal transfer': {
    pillBg: 'bg-[#eef2ff]',
    pillText: 'text-[#4338ca]',
    iconBg: 'bg-[#eef2ff]',
    barColor: '#4f46e5',
    shortLabel: 'Personal transfer',
  },
  Other: {
    pillBg: 'bg-[#f2f3f7]',
    pillText: 'text-[#64748b]',
    iconBg: 'bg-[#f2f3f7]',
    barColor: '#64748b',
    shortLabel: 'Other',
  },
};

export function formatVnd(amount: number, showSign = false, direction: 'OUT' | 'IN' = 'OUT'): string {
  const formatted = new Intl.NumberFormat('vi-VN').format(Math.abs(amount));
  if (!showSign) {
    return `${formatted}đ`;
  }
  return direction === 'IN' ? `+${formatted}đ` : `-${formatted}đ`;
}

export function formatTxTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) {
    return iso;
  }
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  const mo = String(d.getMonth() + 1).padStart(2, '0');
  return `${hh}:${mm} - ${dd}/${mo}`;
}

export function extractYearMonth(iso: string): string {
  const isoMatch = /^(\d{4}-\d{2})/.exec(iso.trim());
  if (isoMatch) {
    return isoMatch[1];
  }
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) {
    return 'unknown';
  }
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}`;
}

export function getAvailableYearMonths<T extends { transaction: { timestamp: string } }>(
  items: T[],
): string[] {
  const months = new Set<string>();
  for (const item of items) {
    const ym = extractYearMonth(item.transaction.timestamp);
    if (ym !== 'unknown') {
      months.add(ym);
    }
  }
  return Array.from(months).sort((a, b) => b.localeCompare(a));
}

export function formatYearMonthLabel(ym: string): string {
  if (ym === 'ALL') {
    return 'All months';
  }
  const match = /^(\d{4})-(\d{2})$/.exec(ym);
  if (!match) {
    return ym;
  }
  const year = Number(match[1]);
  const monthIndex = Number(match[2]) - 1;
  const date = new Date(Date.UTC(year, monthIndex, 1));
  return new Intl.DateTimeFormat('en-US', {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(date);
}

export interface DeltaDisplay {
  label: string;
  colorClass: string;
  direction: 'up' | 'down' | 'flat';
}

export function getDeltaDisplay(changeVsLastMonth: number | null): DeltaDisplay {
  if (changeVsLastMonth === null) {
    return {
      label: 'New vs last mo',
      colorClass: 'text-[#7b7b87]',
      direction: 'flat',
    };
  }

  const deltaPct = Math.round(changeVsLastMonth * 100);
  if (deltaPct > 5) {
    return {
      label: `+${deltaPct}% vs last mo`,
      colorClass: 'text-[#ce495b]',
      direction: 'up',
    };
  }
  if (deltaPct > 0) {
    return {
      label: `+${deltaPct}% vs last mo`,
      colorClass: 'text-[#7b7b87]',
      direction: 'up',
    };
  }
  if (deltaPct < 0) {
    return {
      label: `${deltaPct}% vs last mo`,
      colorClass: 'text-[#12a850]',
      direction: 'down',
    };
  }
  return {
    label: '0% vs last mo',
    colorClass: 'text-[#7b7b87]',
    direction: 'flat',
  };
}
