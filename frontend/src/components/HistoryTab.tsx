import { useMemo } from 'react';
import { ChevronDown, Search, Sparkles } from 'lucide-react';
import {
  extractYearMonth,
  formatYearMonthLabel,
  getAvailableYearMonths,
} from '../constants/categories';
import type { Category, LabeledTransaction } from '../types/domain';
import { TransactionRow } from './TransactionRow';

export type HistoryFilterKey =
  | 'ALL'
  | 'NEEDS_REVIEW'
  | 'SUGGESTED'
  | 'AUTO_LABELED'
  | 'USER_LABELED';

interface HistoryTabProps {
  transactions: LabeledTransaction[];
  filter: HistoryFilterKey;
  onFilterChange: (filter: HistoryFilterKey) => void;
  selectedMonth: string;
  onMonthChange: (month: string) => void;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  onSelectTransaction: (tx: LabeledTransaction) => void;
  onQuickLabel: (transactionId: string, category: Category) => Promise<void>;
  savingId: string | null;
}

const FILTERS: { key: HistoryFilterKey; label: string }[] = [
  { key: 'ALL', label: 'All' },
  { key: 'NEEDS_REVIEW', label: 'Needs Review' },
  { key: 'SUGGESTED', label: 'Suggested' },
  { key: 'AUTO_LABELED', label: 'Auto' },
  { key: 'USER_LABELED', label: 'By You' },
];

export function HistoryTab({
  transactions,
  filter,
  onFilterChange,
  selectedMonth,
  onMonthChange,
  searchQuery,
  onSearchChange,
  onSelectTransaction,
  onQuickLabel,
  savingId,
}: HistoryTabProps) {
  const availableMonths = useMemo(() => getAvailableYearMonths(transactions), [transactions]);

  const activeMonth = useMemo(() => {
    if (selectedMonth === 'ALL') return 'ALL';
    if (selectedMonth && availableMonths.includes(selectedMonth)) return selectedMonth;
    return availableMonths[0] ?? 'ALL';
  }, [availableMonths, selectedMonth]);

  const needsReviewItems = useMemo(
    () =>
      transactions.filter(
        (t) => t.state === 'UNCLASSIFIED' || Boolean(t.is_suggested),
      ),
    [transactions],
  );

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return transactions.filter((item) => {
      if (activeMonth !== 'ALL' && extractYearMonth(item.transaction.timestamp) !== activeMonth) {
        return false;
      }
      if (filter === 'NEEDS_REVIEW') {
        if (item.state !== 'UNCLASSIFIED' && !item.is_suggested) return false;
      } else if (filter === 'SUGGESTED') {
        if (!item.is_suggested) return false;
      } else if (filter === 'AUTO_LABELED') {
        if (item.state !== 'AUTO_LABELED' || item.is_suggested) return false;
      } else if (filter !== 'ALL' && item.state !== filter) {
        return false;
      }
      if (!q) return true;
      return (
        item.transaction.receiver.display_name.toLowerCase().includes(q) ||
        item.transaction.context.transfer_message.toLowerCase().includes(q) ||
        (item.category ?? 'unclassified').toLowerCase().includes(q)
      );
    });
  }, [transactions, activeMonth, filter, searchQuery]);

  return (
    <div className="p-4 space-y-3.5">
      {/* Search Bar */}
      <div className="bg-white rounded-full h-10 px-3.5 flex items-center gap-2 border border-[#ebecf2]">
        <Search className="size-4 text-[#797984] shrink-0" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search receiver, category, or note..."
          className="w-full text-[12px] text-[#24242c] placeholder:text-[#8d8d99] outline-none bg-transparent"
        />
      </div>

      {/* Review Batch Card (includes both UNCLASSIFIED and SUGGESTED items) */}
      {needsReviewItems.length > 0 && (
        <div className="rounded-2xl bg-[#fff4f8] border border-[#f8d7e6] p-3.5 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 text-[12.5px] font-bold text-[#98005c]">
              <Sparkles className="size-3.5" />
              <span>Needs Classification ({needsReviewItems.length})</span>
            </div>
            <button
              type="button"
              onClick={() => {
                onFilterChange('NEEDS_REVIEW');
                onMonthChange('ALL');
              }}
              className="text-[11px] font-bold text-[#ad006c] hover:underline cursor-pointer"
            >
              Show queue
            </button>
          </div>
          <p className="text-[11px] text-[#7a4b66]">
            Includes unclassified and AI-suggested transactions — confirm or pick a category.
          </p>
        </div>
      )}

      {/* Filter Pills */}
      <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-0.5">
        {FILTERS.map((f) => {
          const active = filter === f.key;
          return (
            <button
              key={f.key}
              type="button"
              onClick={() => onFilterChange(f.key)}
              className={`shrink-0 px-3 py-1.5 rounded-full text-[11px] font-semibold transition cursor-pointer ${
                active
                  ? 'bg-[#ad006c] text-white'
                  : 'bg-white text-[#5d5d6b] border border-[#ececf2]'
              }`}
            >
              {f.label}
            </button>
          );
        })}
      </div>

      {/* Filtered Transactions */}
      <div className="bg-white rounded-2xl px-3.5 py-2 shadow-[0_2px_10px_rgba(20,20,30,0.03)]">
        <div className="flex items-center justify-between py-2 border-b border-[#f1f1f6] text-[11px]">
          <div className="relative inline-flex items-center">
            <select
              aria-label="Filter history by month and year"
              value={activeMonth}
              onChange={(e) => onMonthChange(e.target.value)}
              className="appearance-none bg-transparent pr-5 py-0.5 font-semibold text-[#4b5668] cursor-pointer outline-none"
            >
              {availableMonths.map((ym) => (
                <option key={ym} value={ym}>
                  {formatYearMonthLabel(ym)}
                </option>
              ))}
              <option value="ALL">All months</option>
            </select>
            <ChevronDown className="pointer-events-none size-3.5 text-[#5b6980] absolute right-0" />
          </div>
          <span className="text-[#6c7c93]">
            {filtered.length === 1 ? '1 transaction' : `${filtered.length} transactions`}
          </span>
        </div>

        {filtered.length === 0 ? (
          <div className="py-10 text-center text-[12px] text-[#7b7b87]">
            No matching transactions in this view.
          </div>
        ) : (
          <div className="divide-y divide-[#eeeef2]">
            {filtered.map((item) => (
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
    </div>
  );
}
