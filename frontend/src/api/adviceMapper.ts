import { ALLOWED_CATEGORIES, FIXED_COST_CATEGORIES } from '../constants/categories';
import { toVoucherDisplay } from '../constants/voucherDisplay';
import { LAST_MONTH_CATEGORY_SPEND, MOCK_ADVICE_TEMPLATES } from '../mocks/advice';
import { MOCK_VOUCHERS } from '../mocks/vouchers';
import type {
  AdviceOut,
  AdviceResponse,
  Category,
  CategoryRow,
  CategorySummaryRow,
  CategoryTotalOut,
  LabeledTransaction,
  ProfileOut,
  VoucherDisplay,
  VoucherOut,
} from '../types/domain';

export interface SpendingStats {
  totalSpent: number;
  unclassifiedCount: number;
  unclassifiedSpent: number;
  totalsByCategory: Map<Category, number>;
  countByCategory: Map<Category, number>;
}

export function computeSpendingStats(transactions: LabeledTransaction[]): SpendingStats {
  const totalsByCategory = new Map<Category, number>();
  const countByCategory = new Map<Category, number>();

  for (const cat of ALLOWED_CATEGORIES) {
    totalsByCategory.set(cat, 0);
    countByCategory.set(cat, 0);
  }

  let totalSpent = 0;
  let unclassifiedCount = 0;
  let unclassifiedSpent = 0;

  for (const item of transactions) {
    if (item.transaction.direction === 'IN') {
      continue;
    }

    const amount = item.transaction.amount;
    totalSpent += amount;

    if (item.state === 'UNCLASSIFIED' || item.category === null) {
      unclassifiedCount += 1;
      unclassifiedSpent += amount;
      totalsByCategory.set('Other', (totalsByCategory.get('Other') ?? 0) + amount);
      countByCategory.set('Other', (countByCategory.get('Other') ?? 0) + 1);
    } else {
      const cat = item.category;
      totalsByCategory.set(cat, (totalsByCategory.get(cat) ?? 0) + amount);
      countByCategory.set(cat, (countByCategory.get(cat) ?? 0) + 1);
    }
  }

  return {
    totalSpent,
    unclassifiedCount,
    unclassifiedSpent,
    totalsByCategory,
    countByCategory,
  };
}

export function summarizeCategories(transactions: LabeledTransaction[]): CategoryTotalOut[] {
  const stats = computeSpendingStats(transactions);
  return ALLOWED_CATEGORIES.map((category) => ({
    category,
    total: stats.totalsByCategory.get(category) ?? 0,
    count: stats.countByCategory.get(category) ?? 0,
  }));
}

export function buildLiveAdviceView(
  adviceOut: AdviceOut,
  summary: CategoryTotalOut[],
  profile: ProfileOut,
  transactions: LabeledTransaction[],
): AdviceResponse {
  const stats = computeSpendingStats(transactions);
  const summaryMap = new Map<Category, CategoryTotalOut>();
  for (const entry of summary) {
    summaryMap.set(entry.category, entry);
  }

  let sourceRows: CategoryRow[] = adviceOut.table;
  if (sourceRows.length === 0) {
    sourceRows = summary.map((entry) => {
      let shareOfIncome = 0;
      if (profile.monthly_income > 0) {
        shareOfIncome = entry.total / profile.monthly_income;
      }
      return {
        category: entry.category,
        total: entry.total,
        share_of_income: shareOfIncome,
        change_vs_last_month: null,
        cuttable: !FIXED_COST_CATEGORIES.has(entry.category),
      };
    });
  }

  let totalSpent = stats.totalSpent;
  if (totalSpent <= 0 && sourceRows.length > 0) {
    totalSpent = sourceRows.reduce((sum, row) => sum + row.total, 0);
  }

  const table: CategorySummaryRow[] = sourceRows
    .map((row) => {
      const summaryEntry = summaryMap.get(row.category);
      let count = stats.countByCategory.get(row.category) ?? 0;
      if (summaryEntry) {
        count = summaryEntry.count;
      }

      let shareOfSpending = 0;
      if (totalSpent > 0) {
        shareOfSpending = row.total / totalSpent;
      }

      const item: CategorySummaryRow = {
        ...row,
        count,
        share_of_spending: shareOfSpending,
      };
      if (row.category === 'Other') {
        item.unclassified_count = stats.unclassifiedCount;
      }
      return item;
    })
    .sort((a, b) => b.total - a.total);

  let unclassifiedShare = 0;
  if (totalSpent > 0) {
    unclassifiedShare = Number((stats.unclassifiedSpent / totalSpent).toFixed(2));
  }

  let message: string | undefined;
  if (adviceOut.status === 'not_enough_data') {
    message = 'Not enough labeled transactions yet for personalized advice.';
  }

  return {
    status: adviceOut.status,
    message,
    monthly_income: profile.monthly_income,
    total_spent: totalSpent,
    unclassified_count: stats.unclassifiedCount,
    unclassified_share: unclassifiedShare,
    table,
    cut_categories: adviceOut.cut_categories,
    advice: adviceOut.advice,
    management_tips: adviceOut.management_tips,
    vouchers: adviceOut.vouchers.map(toVoucherDisplay),
  };
}

export function buildMockAdviceView(
  transactions: LabeledTransaction[],
  monthlyIncome: number,
  templateIndex: number,
): AdviceResponse {
  const stats = computeSpendingStats(transactions);
  const outgoingCount = transactions.filter((t) => t.transaction.direction !== 'IN').length;

  const table: CategorySummaryRow[] = ALLOWED_CATEGORIES.map((category) => {
    const total = stats.totalsByCategory.get(category) ?? 0;
    const count = stats.countByCategory.get(category) ?? 0;
    const prev = LAST_MONTH_CATEGORY_SPEND[category] || total || 1;

    let change: number | null = null;
    if (prev > 0) {
      change = Number(((total - prev) / prev).toFixed(2));
    }

    let shareOfSpending = 0;
    if (stats.totalSpent > 0) {
      shareOfSpending = total / stats.totalSpent;
    }

    let shareOfIncome = 0;
    if (monthlyIncome > 0) {
      shareOfIncome = total / monthlyIncome;
    }

    const row: CategorySummaryRow = {
      category,
      total,
      count,
      share_of_spending: shareOfSpending,
      share_of_income: shareOfIncome,
      change_vs_last_month: change,
      cuttable: !FIXED_COST_CATEGORIES.has(category),
    };
    if (category === 'Other') {
      row.unclassified_count = stats.unclassifiedCount;
    }
    return row;
  }).sort((a, b) => b.total - a.total);

  const template = MOCK_ADVICE_TEMPLATES[templateIndex % MOCK_ADVICE_TEMPLATES.length];
  const voucherMap = new Map<string, VoucherOut>();
  for (const voucher of MOCK_VOUCHERS) {
    voucherMap.set(voucher.voucher_id, voucher);
  }

  const vouchers: VoucherDisplay[] = [];
  for (const pick of template.voucher_picks) {
    const voucher = voucherMap.get(pick.voucher_id);
    if (voucher) {
      vouchers.push(toVoucherDisplay({ ...voucher, why: pick.why }));
    }
  }

  let dynamicTip = 'All November transactions are categorized — your monthly shares are up to date.';
  if (stats.unclassifiedCount === 1) {
    dynamicTip = 'Confirm your 1 unclassified transfer so your Other bucket stays clean.';
  } else if (stats.unclassifiedCount > 1) {
    dynamicTip = `Confirm your ${stats.unclassifiedCount} unclassified transfers so your Other bucket stays clean.`;
  }

  const managementTips = template.management_tips.map((tip, idx) => {
    if (idx === 1) {
      return dynamicTip;
    }
    return tip;
  });

  let unclassifiedShare = 0;
  if (stats.totalSpent > 0) {
    unclassifiedShare = Number((stats.unclassifiedSpent / stats.totalSpent).toFixed(2));
  }

  const hasEnough = outgoingCount >= 5;
  return {
    status: hasEnough ? 'ok' : 'not_enough_data',
    message: hasEnough ? undefined : 'Not enough labeled transactions yet for personalized advice.',
    monthly_income: monthlyIncome,
    total_spent: stats.totalSpent,
    unclassified_count: stats.unclassifiedCount,
    unclassified_share: unclassifiedShare,
    table,
    cut_categories: template.cut_categories,
    advice: template.advice,
    management_tips: managementTips,
    vouchers,
  };
}
