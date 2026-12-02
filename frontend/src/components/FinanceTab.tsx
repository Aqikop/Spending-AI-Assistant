import { useMemo, useState } from 'react';
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  ChevronDown,
  ChevronRight,
  RefreshCw,
  Sparkles,
  Tag,
  X,
} from 'lucide-react';
import { computeSpendingStats } from '../api/adviceMapper';
import {
  ALLOWED_CATEGORIES,
  CATEGORY_STYLES,
  extractYearMonth,
  FIXED_COST_CATEGORIES,
  formatVnd,
  formatYearMonthLabel,
  getAvailableYearMonths,
  getDeltaDisplay,
} from '../constants/categories';
import type {
  AdviceResponse,
  Category,
  CategorySummaryRow,
  LabeledTransaction,
} from '../types/domain';
import { CategoryBadgeIcon } from './CategoryBadgeIcon';
import { TransactionRow } from './TransactionRow';
import { VoucherTicket } from './VoucherTicket';

interface FinanceTabProps {
  adviceData: AdviceResponse | null;
  adviceMonth: string | null;
  transactions: LabeledTransaction[];
  monthlyIncome: number;
  claimedVouchers: Set<string>;
  loading: boolean;
  savingId: string | null;
  onRefreshAdvice: (month?: string) => Promise<void>;
  onOpenDeals: () => void;
  onToggleClaimVoucher: (voucherId: string) => void;
  onSelectTransaction: (item: LabeledTransaction) => void;
  onQuickLabel: (transactionId: string, category: Category) => Promise<void>;
}

const DONUT_RADIUS = 64;
const DONUT_CIRCUMFERENCE = 2 * Math.PI * DONUT_RADIUS;

interface DonutSegment {
  row: CategorySummaryRow;
  color: string;
  pct: number;
  dashLength: number;
  dashOffset: number;
}

function buildDonutSegments(rows: CategorySummaryRow[]): DonutSegment[] {
  const total = rows.reduce((sum, r) => sum + r.total, 0);
  if (total <= 0) return [];

  let cumulative = 0;
  return rows.map((row) => {
    const fraction = row.total / total;
    const arcLen = fraction * DONUT_CIRCUMFERENCE;
    const gap = rows.length > 1 ? Math.min(2.2, arcLen * 0.22) : 0;
    const segment: DonutSegment = {
      row,
      color: CATEGORY_STYLES[row.category].barColor,
      pct: Math.round(fraction * 100),
      dashLength: Math.max(arcLen - gap, 1.5),
      dashOffset: -cumulative,
    };
    cumulative += arcLen;
    return segment;
  });
}

function getRefreshButtonLabel(loading: boolean): string {
  return loading ? 'Thinking...' : 'Get Advice';
}

function getFallbackNotice(adviceData: AdviceResponse): string | null {
  if (adviceData.status === 'ai_unavailable') {
    return adviceData.message ?? 'AI advice is temporarily unavailable. Please try again.';
  }
  if (adviceData.status === 'not_enough_data' || !adviceData.advice) {
    return adviceData.message ?? 'Not enough labeled data in this month yet for spending advice.';
  }
  return null;
}

function matchesSelectedCategory(item: LabeledTransaction, category: Category): boolean {
  if (item.transaction.direction === 'IN') {
    return false;
  }
  if (category === 'Other') {
    return item.category === 'Other' || item.state === 'UNCLASSIFIED' || item.category === null;
  }
  return item.category === category;
}

export function FinanceTab({
  adviceData,
  adviceMonth,
  transactions,
  monthlyIncome,
  claimedVouchers,
  loading,
  savingId,
  onRefreshAdvice,
  onOpenDeals,
  onToggleClaimVoucher,
  onSelectTransaction,
  onQuickLabel,
}: FinanceTabProps) {
  const [selectedCategory, setSelectedCategory] = useState<Category | null>(null);
  const [selectedMonth, setSelectedMonth] = useState<string>('');

  const availableMonths = useMemo(() => getAvailableYearMonths(transactions), [transactions]);

  const activeMonth = useMemo(() => {
    if (selectedMonth === 'ALL') return 'ALL';
    if (selectedMonth && availableMonths.includes(selectedMonth)) return selectedMonth;
    return availableMonths[0] ?? 'ALL';
  }, [availableMonths, selectedMonth]);

  const monthTransactions = useMemo(() => {
    if (activeMonth === 'ALL') {
      return transactions;
    }
    return transactions.filter(
      (item) => extractYearMonth(item.transaction.timestamp) === activeMonth,
    );
  }, [transactions, activeMonth]);

  const periodStats = useMemo(() => computeSpendingStats(monthTransactions), [monthTransactions]);

  const chartRows = useMemo(() => {
    const income = adviceData?.monthly_income ?? monthlyIncome;
    return ALLOWED_CATEGORIES.map((category): CategorySummaryRow => {
      const total = periodStats.totalsByCategory.get(category) ?? 0;
      const count = periodStats.countByCategory.get(category) ?? 0;
      const shareOfSpending = periodStats.totalSpent > 0 ? total / periodStats.totalSpent : 0;
      const shareOfIncome = income > 0 ? total / income : 0;
      const row: CategorySummaryRow = {
        category,
        total,
        count,
        share_of_spending: shareOfSpending,
        share_of_income: shareOfIncome,
        change_vs_last_month: null,
        cuttable: !FIXED_COST_CATEGORIES.has(category),
      };
      if (category === 'Other') {
        row.unclassified_count = periodStats.unclassifiedCount;
      }
      return row;
    })
      .filter((row) => row.total > 0)
      .sort((a, b) => b.total - a.total);
  }, [adviceData, monthlyIncome, periodStats]);

  const displayedTotalSpent = periodStats.totalSpent;
  const segments = useMemo(() => buildDonutSegments(chartRows), [chartRows]);

  const selectedCategoryTransactions = useMemo(() => {
    if (selectedCategory === null) return [];
    return monthTransactions.filter((item) => matchesSelectedCategory(item, selectedCategory));
  }, [monthTransactions, selectedCategory]);

  const notableChanges = useMemo(() => {
    if (!adviceData) return [];
    return adviceData.table
      .filter((row) => {
        if (row.total <= 0 || row.change_vs_last_month === null) return false;
        return Math.round(row.change_vs_last_month * 100) !== 0;
      })
      .sort(
        (a, b) =>
          b.total * Math.abs(b.change_vs_last_month ?? 0) -
          a.total * Math.abs(a.change_vs_last_month ?? 0),
      )
      .slice(0, 4);
  }, [adviceData]);

  const outgoingCount = monthTransactions.filter((t) => t.transaction.direction !== 'IN').length;
  const transactionCountLabel =
    outgoingCount === 1 ? '1 transaction' : `${outgoingCount} transactions`;
  const activeMonthLabel = formatYearMonthLabel(activeMonth);
  const adviceMonthArg = activeMonth !== 'ALL' ? activeMonth : undefined;
  const fallbackNotice = adviceData ? getFallbackNotice(adviceData) : null;
  const activeSegment = segments.find((s) => s.row.category === selectedCategory) ?? null;
  const monthMismatch =
    adviceData !== null &&
    adviceMonth !== null &&
    activeMonth !== 'ALL' &&
    adviceMonth !== activeMonth;

  return (
    <div className="p-4 space-y-4">
      {/* Spend-by-Category Donut Chart + Flat Interactive Legend */}
      <div className="rounded-2xl bg-white p-4 shadow-[0_2px_10px_rgba(20,20,30,0.03)] space-y-4">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h2 className="text-[15px] font-bold text-[#272732]">Spend by Category</h2>
            <p className="text-[10.5px] text-[#7b7b87]">
              Tap any category to see its transactions · {transactionCountLabel}
            </p>
          </div>
          <div className="relative inline-flex items-center rounded-full bg-[#f0f6fd] hover:bg-[#e5effb] px-2.5 py-1 transition shrink-0">
            <select
              aria-label="Select month and year for Spend by Category"
              value={activeMonth}
              onChange={(e) => {
                setSelectedMonth(e.target.value);
                setSelectedCategory(null);
              }}
              className="appearance-none bg-transparent pr-4 text-[10.5px] font-semibold text-[#3f4b5e] cursor-pointer outline-none"
            >
              {availableMonths.map((ym) => (
                <option key={ym} value={ym}>
                  {formatYearMonthLabel(ym)}
                </option>
              ))}
              <option value="ALL">All months</option>
            </select>
            <ChevronDown className="pointer-events-none size-3 text-[#5b6980] absolute right-2" />
          </div>
        </div>

        {segments.length === 0 ? (
          <p className="py-8 text-center text-[12px] text-[#7b7b87]">
            No outgoing spending recorded for {activeMonthLabel.toLowerCase()}.
          </p>
        ) : (
          <>
            {/* Donut SVG */}
            <div className="relative mx-auto size-[184px] flex items-center justify-center">
              <svg viewBox="0 0 180 180" className="size-full -rotate-90">
                <circle
                  cx={90}
                  cy={90}
                  r={DONUT_RADIUS}
                  fill="transparent"
                  stroke="#f2f3f7"
                  strokeWidth={26}
                />
                {segments.map((seg) => {
                  const isSelected = selectedCategory === seg.row.category;
                  const isDimmed = selectedCategory !== null && !isSelected;
                  return (
                    <circle
                      key={seg.row.category}
                      cx={90}
                      cy={90}
                      r={DONUT_RADIUS}
                      fill="transparent"
                      stroke={seg.color}
                      strokeWidth={isSelected ? 30 : 25}
                      strokeDasharray={`${seg.dashLength} ${DONUT_CIRCUMFERENCE}`}
                      strokeDashoffset={seg.dashOffset}
                      opacity={isDimmed ? 0.28 : 1}
                      className="cursor-pointer transition-all duration-200"
                      onClick={() =>
                        setSelectedCategory((prev) =>
                          prev === seg.row.category ? null : seg.row.category,
                        )
                      }
                    />
                  );
                })}
              </svg>

              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center px-6 text-center">
                {activeSegment ? (
                  <>
                    <span className="text-[10px] font-semibold text-[#6d6d7a] leading-tight line-clamp-1">
                      {CATEGORY_STYLES[activeSegment.row.category].shortLabel}
                    </span>
                    <span className="text-[14.5px] font-extrabold text-[#24242c] mt-0.5">
                      {formatVnd(activeSegment.row.total)}
                    </span>
                    <span className="text-[10px] font-semibold text-[#ad006c]">
                      {activeSegment.pct}% of spend
                    </span>
                  </>
                ) : (
                  <>
                    <span className="text-[10px] font-medium text-[#7b7b87]">Total Spend</span>
                    <span className="text-[14.5px] font-extrabold text-[#24242c] mt-0.5">
                      {formatVnd(displayedTotalSpent)}
                    </span>
                    <span className="text-[10px] text-[#898995]">
                      {segments.length} categories
                    </span>
                  </>
                )}
              </div>
            </div>

            {/* Clean Flat Category List with Category Logos */}
            <div className="divide-y divide-[#f3f3f7]">
              {segments.map((seg) => {
                const { row, color, pct } = seg;
                const isActive = selectedCategory === row.category;
                const showUnclassifiedBadge =
                  row.category === 'Other' && (row.unclassified_count ?? 0) > 0;

                return (
                  <button
                    key={row.category}
                    type="button"
                    onClick={() =>
                      setSelectedCategory((prev) =>
                        prev === row.category ? null : row.category,
                      )
                    }
                    className={`w-full py-2.5 px-2 flex items-center justify-between gap-2 text-left rounded-lg transition cursor-pointer ${
                      isActive ? 'bg-[#fdf2f8]' : 'hover:bg-[#fafafa]'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <CategoryBadgeIcon category={row.category} size="md" dotColor={color} />
                      <span className="text-[12.5px] font-medium text-[#30303b] truncate">
                        {row.category}
                      </span>
                      {showUnclassifiedBadge && (
                        <span className="px-1.5 py-0.5 rounded bg-[#fff0f2] text-[#ce495b] text-[9px] font-semibold shrink-0">
                          {row.unclassified_count} unclassified
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <span className="text-[11px] font-medium text-[#7b7b87] w-8 text-right">
                        {pct}%
                      </span>
                      <span className="text-[12.5px] font-bold text-[#24242c] tabular-nums">
                        {formatVnd(row.total)}
                      </span>
                      <ChevronRight
                        className={`size-3.5 text-[#9a9aa6] transition-transform ${
                          isActive ? 'rotate-90 text-[#ad006c]' : ''
                        }`}
                      />
                    </div>
                  </button>
                );
              })}
            </div>
          </>
        )}
      </div>

      {/* Category Transaction History Drill-Down */}
      {selectedCategory !== null && (
        <div className="rounded-2xl bg-white p-4 shadow-[0_2px_10px_rgba(20,20,30,0.03)] space-y-2.5">
          <div className="flex items-center justify-between gap-2 pb-2 border-b border-[#f1f1f6]">
            <div className="flex items-center gap-2">
              <CategoryBadgeIcon category={selectedCategory} size="sm" />
              <div>
                <h3 className="text-[13.5px] font-bold text-[#272732]">
                  {selectedCategory} · {activeMonthLabel}
                </h3>
                <p className="text-[10.5px] text-[#7b7b87]">
                  {selectedCategoryTransactions.length === 1
                    ? '1 transaction'
                    : `${selectedCategoryTransactions.length} transactions`}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSelectedCategory(null)}
              aria-label="Close category transactions"
              className="size-7 rounded-full bg-[#f5f5f8] hover:bg-[#ebebf0] text-[#5d5d6b] flex items-center justify-center cursor-pointer"
            >
              <X className="size-3.5" />
            </button>
          </div>

          {selectedCategoryTransactions.length === 0 ? (
            <p className="py-4 text-center text-[11.5px] text-[#7b7b87]">
              No transactions in this category for {activeMonthLabel.toLowerCase()}.
            </p>
          ) : (
            <div className="max-h-[300px] overflow-y-auto momo-scroll pr-1 divide-y divide-[#eeeef2]">
              {selectedCategoryTransactions.map((item) => (
                <TransactionRow
                  key={item.transaction.transaction_id}
                  item={item}
                  onOpenDetail={onSelectTransaction}
                  onQuickLabel={onQuickLabel}
                  saving={savingId === item.transaction.transaction_id}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* AI Spending Advice Block (only fetched when user taps Get Advice) */}
      <div className="rounded-2xl bg-white p-4 shadow-[0_2px_10px_rgba(20,20,30,0.03)] space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="size-7 rounded-xl bg-[#fdecf6] text-[#ad006c] flex items-center justify-center">
              <Sparkles className="size-4" />
            </span>
            <div>
              <h2 className="text-[14.5px] font-bold text-[#272732]">AI Spending Advice</h2>
              <p className="text-[10px] text-[#7b7b87]">
                {adviceMonth
                  ? `Analyzed for ${formatYearMonthLabel(adviceMonth)}`
                  : `Ready for ${activeMonthLabel}`}
              </p>
            </div>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => void onRefreshAdvice(adviceMonthArg)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#ad006c] hover:bg-[#93005b] text-white text-[11px] font-semibold transition cursor-pointer disabled:opacity-60"
          >
            <RefreshCw className={`size-3 ${loading ? 'animate-spin' : ''}`} />
            {getRefreshButtonLabel(loading)}
          </button>
        </div>

        {adviceData === null ? (
          <div className="rounded-xl bg-[#fcf7fa] border border-[#f8dfee] p-3.5 text-[12px] text-[#595966] leading-relaxed">
            Tap <span className="font-bold text-[#ad006c]">Get Advice</span> to analyze{' '}
            <span className="font-semibold text-[#272732]">{activeMonthLabel}</span> spending and
            get personalized AI tips & matched vouchers.
          </div>
        ) : (
          <>
            {monthMismatch && adviceMonth && (
              <div className="rounded-xl bg-[#fff8ec] border border-[#f5dca6] px-3 py-2 text-[11px] text-[#8c5200]">
                Showing advice from {formatYearMonthLabel(adviceMonth)}. Tap{' '}
                <span className="font-bold">Get Advice</span> to analyze {activeMonthLabel}.
              </div>
            )}

            {fallbackNotice ? (
              <div className="rounded-xl bg-[#f7f8fa] p-3 text-[12px] text-[#5c5c69]">
                {fallbackNotice}
              </div>
            ) : (
              <>
                {adviceData.cut_categories.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[10.5px] font-semibold text-[#7b7b87]">
                      Focus to trim:
                    </span>
                    {adviceData.cut_categories.map((cat) => (
                      <span
                        key={cat}
                        className={`px-2 py-0.5 rounded-md text-[10.5px] font-semibold ${CATEGORY_STYLES[cat].pillBg} ${CATEGORY_STYLES[cat].pillText}`}
                      >
                        {cat}
                      </span>
                    ))}
                  </div>
                )}

                <p className="text-[12.5px] text-[#30303b] leading-relaxed bg-[#fcf7fa] border border-[#f8dfee] rounded-xl p-3">
                  {adviceData.advice}
                </p>

                {notableChanges.length > 0 && (
                  <div className="rounded-xl bg-[#f7f8fa] px-3 py-2.5 space-y-1.5">
                    <p className="text-[10.5px] font-semibold text-[#6b6b78]">
                      Changes vs last month
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {notableChanges.map((row) => {
                        const delta = getDeltaDisplay(row.change_vs_last_month);
                        const pct = Math.round((row.change_vs_last_month ?? 0) * 100);
                        const signedPct = pct > 0 ? `+${pct}%` : `${pct}%`;
                        return (
                          <span
                            key={row.category}
                            className={`inline-flex items-center gap-0.5 px-2 py-0.5 rounded-full bg-white border border-[#ececf2] text-[10.5px] font-semibold ${delta.colorClass}`}
                          >
                            {delta.direction === 'up' && <ArrowUpRight className="size-3" />}
                            {delta.direction === 'down' && <ArrowDownRight className="size-3" />}
                            {CATEGORY_STYLES[row.category].shortLabel} {signedPct}
                          </span>
                        );
                      })}
                    </div>
                  </div>
                )}

                {adviceData.management_tips.length > 0 && (
                  <ul className="space-y-1.5">
                    {adviceData.management_tips.map((tip, idx) => (
                      <li key={idx} className="flex items-start gap-2 text-[11.5px] text-[#454552]">
                        <span className="mt-1 size-1.5 rounded-full bg-[#ad006c] shrink-0" />
                        <span>{tip}</span>
                      </li>
                    ))}
                  </ul>
                )}

                {adviceData.vouchers.length > 0 && (
                  <div className="pt-2.5 border-t border-[#f1f1f6] space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1.5 text-[12px] font-bold text-[#272732]">
                        <Tag className="size-3.5 text-[#ad006c]" />
                        Recommended Vouchers ({adviceData.vouchers.length})
                      </span>
                      <button
                        type="button"
                        onClick={onOpenDeals}
                        className="inline-flex items-center gap-1 text-[11px] font-bold text-[#ad006c] hover:underline cursor-pointer"
                      >
                        All Deals <ArrowRight className="size-3" />
                      </button>
                    </div>
                    <div className="space-y-2">
                      {adviceData.vouchers.map((voucher) => (
                        <VoucherTicket
                          key={voucher.voucher_id}
                          voucher={voucher}
                          isAiPick
                          isClaimed={claimedVouchers.has(voucher.voucher_id)}
                          onToggleClaim={onToggleClaimVoucher}
                        />
                      ))}
                    </div>
                  </div>
                )}

                {adviceData.vouchers.length === 0 && (
                  <div className="pt-2 border-t border-[#f1f1f6] flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-[11px] text-[#6d6d7a]">
                      <Tag className="size-3.5 text-[#ad006c]" />
                      Explore partner vouchers in Deals
                    </span>
                    <button
                      type="button"
                      onClick={onOpenDeals}
                      className="inline-flex items-center gap-1 text-[11px] font-bold text-[#ad006c] hover:underline cursor-pointer"
                    >
                      Open Deals <ArrowRight className="size-3" />
                    </button>
                  </div>
                )}
              </>
            )}
          </>
        )}
      </div>
    </div>
  );
}
