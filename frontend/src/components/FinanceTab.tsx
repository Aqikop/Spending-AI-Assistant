import { useMemo, useState } from 'react';
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  ChevronDown,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Tag,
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

interface FinanceTabProps {
  adviceData: AdviceResponse | null;
  transactions: LabeledTransaction[];
  loading: boolean;
  onRefreshAdvice: () => Promise<void>;
  onOpenDeals: () => void;
}

type CategoryGroupFilter = 'ALL' | 'FLEXIBLE' | 'ESSENTIAL';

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
    return adviceData.message ?? 'Not enough data yet to generate spending advice.';
  }
  return null;
}

export function FinanceTab({
  adviceData,
  transactions,
  loading,
  onRefreshAdvice,
  onOpenDeals,
}: FinanceTabProps) {
  const [selectedCategory, setSelectedCategory] = useState<Category | null>(null);
  const [groupFilter, setGroupFilter] = useState<CategoryGroupFilter>('ALL');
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
    if (!adviceData) return [];

    // Prefer computing directly from the selected month's transactions so totals match Recent/History.
    if (transactions.length > 0) {
      const monthlyIncome = adviceData.monthly_income;
      return ALLOWED_CATEGORIES.map((category): CategorySummaryRow => {
        const total = periodStats.totalsByCategory.get(category) ?? 0;
        const count = periodStats.countByCategory.get(category) ?? 0;
        const shareOfSpending = periodStats.totalSpent > 0 ? total / periodStats.totalSpent : 0;
        const shareOfIncome = monthlyIncome > 0 ? total / monthlyIncome : 0;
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
    }

    return adviceData.table.filter((row) => row.total > 0);
  }, [adviceData, periodStats, transactions.length]);

  const displayedTotalSpent =
    transactions.length > 0 ? periodStats.totalSpent : (adviceData?.total_spent ?? 0);

  const segments = useMemo(() => buildDonutSegments(chartRows), [chartRows]);

  const flexibleSegments = useMemo(
    () => segments.filter((s) => s.row.cuttable),
    [segments],
  );
  const essentialSegments = useMemo(
    () => segments.filter((s) => !s.row.cuttable),
    [segments],
  );

  const flexibleTotal = useMemo(
    () => flexibleSegments.reduce((sum, s) => sum + s.row.total, 0),
    [flexibleSegments],
  );
  const essentialTotal = useMemo(
    () => essentialSegments.reduce((sum, s) => sum + s.row.total, 0),
    [essentialSegments],
  );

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

  if (!adviceData) {
    return (
      <div className="p-4 space-y-3">
        <div className="h-24 rounded-2xl bg-white animate-pulse" />
        <div className="h-64 rounded-2xl bg-white animate-pulse" />
        <div className="h-40 rounded-2xl bg-white animate-pulse" />
      </div>
    );
  }

  const totalForSplit = flexibleTotal + essentialTotal;
  const flexiblePct = totalForSplit > 0 ? Math.round((flexibleTotal / totalForSplit) * 100) : 0;
  const essentialPct = totalForSplit > 0 ? 100 - flexiblePct : 0;

  const outgoingCount = monthTransactions.filter((t) => t.transaction.direction !== 'IN').length;
  const transactionCountLabel =
    outgoingCount === 1 ? '1 transaction' : `${outgoingCount} transactions`;
  const activeMonthLabel = formatYearMonthLabel(activeMonth);
  const fallbackNotice = getFallbackNotice(adviceData);
  const activeSegment = segments.find((s) => s.row.category === selectedCategory) ?? null;

  function isSegmentHighlighted(seg: DonutSegment): boolean {
    if (selectedCategory !== null) {
      return seg.row.category === selectedCategory;
    }
    if (groupFilter === 'FLEXIBLE') return seg.row.cuttable;
    if (groupFilter === 'ESSENTIAL') return !seg.row.cuttable;
    return true;
  }

  function toggleGroupFilter(target: 'FLEXIBLE' | 'ESSENTIAL') {
    setSelectedCategory(null);
    setGroupFilter((prev) => (prev === target ? 'ALL' : target));
  }

  function renderLegendRow(seg: DonutSegment) {
    const { row, color, pct } = seg;
    const isActive = selectedCategory === row.category;
    const showUnclassifiedBadge =
      row.category === 'Other' && (row.unclassified_count ?? 0) > 0;

    return (
      <button
        key={row.category}
        type="button"
        onClick={() => {
          setGroupFilter('ALL');
          setSelectedCategory((prev) => (prev === row.category ? null : row.category));
        }}
        className={`w-full py-2 px-2 flex items-center justify-between gap-2 text-left rounded-lg transition cursor-pointer ${
          isActive ? 'bg-[#fdf2f8]' : 'hover:bg-[#fafafa]'
        }`}
      >
        <div className="flex items-center gap-2 min-w-0">
          <span
            className="size-2.5 rounded-full shrink-0"
            style={{ backgroundColor: color }}
          />
          <span className="text-[12px] font-medium text-[#30303b] truncate">
            {row.category}
          </span>
          {showUnclassifiedBadge && (
            <span className="px-1.5 py-0.5 rounded bg-[#fff0f2] text-[#ce495b] text-[9px] font-semibold shrink-0">
              {row.unclassified_count} unclassified
            </span>
          )}
        </div>

        <div className="flex items-center gap-2.5 shrink-0">
          <span className="text-[11px] font-medium text-[#7b7b87] w-8 text-right">
            {pct}%
          </span>
          <span className="text-[12px] font-bold text-[#24242c] tabular-nums">
            {formatVnd(row.total)}
          </span>
        </div>
      </button>
    );
  }

  return (
    <div className="p-4 space-y-4">
      {/* Spend-by-Category Donut Chart */}
      <div className="rounded-2xl bg-white p-4 shadow-[0_2px_10px_rgba(20,20,30,0.03)] space-y-4">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h2 className="text-[15px] font-bold text-[#272732]">Spend by Category</h2>
            <p className="text-[10.5px] text-[#7b7b87]">
              Tap any slice or card to filter · {transactionCountLabel}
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
                  const highlighted = isSegmentHighlighted(seg);
                  const isSelected = selectedCategory === seg.row.category;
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
                      opacity={highlighted ? 1 : 0.25}
                      className="cursor-pointer transition-all duration-200"
                      onClick={() => {
                        setGroupFilter('ALL');
                        setSelectedCategory((prev) =>
                          prev === seg.row.category ? null : seg.row.category,
                        );
                      }}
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
                ) : groupFilter === 'FLEXIBLE' ? (
                  <>
                    <span className="text-[10px] font-semibold text-[#ad006c]">Flexible</span>
                    <span className="text-[14.5px] font-extrabold text-[#24242c] mt-0.5">
                      {formatVnd(flexibleTotal)}
                    </span>
                    <span className="text-[10px] text-[#7b7b87]">{flexiblePct}% of spend</span>
                  </>
                ) : groupFilter === 'ESSENTIAL' ? (
                  <>
                    <span className="text-[10px] font-semibold text-[#4b5668]">
                      Essential Bills
                    </span>
                    <span className="text-[14.5px] font-extrabold text-[#24242c] mt-0.5">
                      {formatVnd(essentialTotal)}
                    </span>
                    <span className="text-[10px] text-[#7b7b87]">{essentialPct}% of spend</span>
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

            {/* Flexible vs Essential Summary Toggle Pills */}
            <div className="grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={() => toggleGroupFilter('FLEXIBLE')}
                className={`text-left rounded-xl p-2.5 border transition cursor-pointer ${
                  groupFilter === 'FLEXIBLE'
                    ? 'bg-[#fdecf6] border-[#e69ac6]'
                    : 'bg-[#f8f9fb] border-[#ececf2] hover:bg-[#f2f4f8]'
                }`}
              >
                <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wide text-[#ad006c]">
                  <span>Flexible</span>
                  <span>{flexiblePct}%</span>
                </div>
                <p className="text-[13.5px] font-extrabold text-[#24242c] mt-0.5 tabular-nums">
                  {formatVnd(flexibleTotal)}
                </p>
                <p className="text-[9.5px] text-[#7b7b87] mt-0.5">Adjustable day-to-day</p>
              </button>

              <button
                type="button"
                onClick={() => toggleGroupFilter('ESSENTIAL')}
                className={`text-left rounded-xl p-2.5 border transition cursor-pointer ${
                  groupFilter === 'ESSENTIAL'
                    ? 'bg-[#eef6ff] border-[#9ec5f0]'
                    : 'bg-[#f8f9fb] border-[#ececf2] hover:bg-[#f2f4f8]'
                }`}
              >
                <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wide text-[#3b5275]">
                  <span>Essential Bills</span>
                  <span>{essentialPct}%</span>
                </div>
                <p className="text-[13.5px] font-extrabold text-[#24242c] mt-0.5 tabular-nums">
                  {formatVnd(essentialTotal)}
                </p>
                <p className="text-[9.5px] text-[#7b7b87] mt-0.5">Rent, utilities & health</p>
              </button>
            </div>

            {/* Grouped Legend */}
            <div className="space-y-3">
              {(groupFilter === 'ALL' || groupFilter === 'FLEXIBLE') &&
                flexibleSegments.length > 0 && (
                  <div>
                    <p className="px-2 pb-1 text-[10px] font-bold uppercase tracking-wider text-[#7b7b87]">
                      Flexible Spending ({flexibleSegments.length})
                    </p>
                    <div className="divide-y divide-[#f3f3f7]">
                      {flexibleSegments.map(renderLegendRow)}
                    </div>
                  </div>
                )}

              {(groupFilter === 'ALL' || groupFilter === 'ESSENTIAL') &&
                essentialSegments.length > 0 && (
                  <div className="rounded-xl bg-[#f8f9fc] p-2 border border-[#eef0f5]">
                    <div className="px-2 pb-1 flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-[#4b5668]">
                        <ShieldCheck className="size-3 text-[#0284c7]" />
                        Essential Bills ({essentialSegments.length})
                      </span>
                      <span className="text-[9.5px] text-[#7b7b87]">Not cut by AI</span>
                    </div>
                    <div className="divide-y divide-[#eceff5]">
                      {essentialSegments.map(renderLegendRow)}
                    </div>
                  </div>
                )}
            </div>
          </>
        )}
      </div>

      {/* AI Spending Advice Block */}
      <div className="rounded-2xl bg-white p-4 shadow-[0_2px_10px_rgba(20,20,30,0.03)] space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="size-7 rounded-xl bg-[#fdecf6] text-[#ad006c] flex items-center justify-center">
              <Sparkles className="size-4" />
            </span>
            <div>
              <h2 className="text-[14.5px] font-bold text-[#272732]">AI Spending Advice</h2>
              <p className="text-[10px] text-[#7b7b87]">Validated against your real totals</p>
            </div>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => void onRefreshAdvice()}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#ad006c] hover:bg-[#93005b] text-white text-[11px] font-semibold transition cursor-pointer disabled:opacity-60"
          >
            <RefreshCw className={`size-3 ${loading ? 'animate-spin' : ''}`} />
            {getRefreshButtonLabel(loading)}
          </button>
        </div>

        {fallbackNotice ? (
          <div className="rounded-xl bg-[#f7f8fa] p-3 text-[12px] text-[#5c5c69]">
            {fallbackNotice}
          </div>
        ) : (
          <>
            {adviceData.cut_categories.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[10.5px] font-semibold text-[#7b7b87]">Focus to trim:</span>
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

            <div className="pt-2 border-t border-[#f1f1f6] flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-[11px] text-[#6d6d7a]">
                <Tag className="size-3.5 text-[#ad006c]" />
                {adviceData.vouchers.length > 0
                  ? `${adviceData.vouchers.length} vouchers matched to these categories`
                  : 'Explore partner vouchers in Deals'}
              </span>
              <button
                type="button"
                onClick={onOpenDeals}
                className="inline-flex items-center gap-1 text-[11px] font-bold text-[#ad006c] hover:underline cursor-pointer"
              >
                Open Deals <ArrowRight className="size-3" />
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
