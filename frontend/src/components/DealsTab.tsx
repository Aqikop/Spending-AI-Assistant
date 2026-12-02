import { useMemo, useState } from 'react';
import { Bookmark, Sparkles, Ticket } from 'lucide-react';
import { CATEGORY_STYLES } from '../constants/categories';
import type { Category, VoucherDisplay } from '../types/domain';
import { CategoryBadgeIcon } from './CategoryBadgeIcon';
import { VoucherTicket } from './VoucherTicket';

interface DealsTabProps {
  recommendedVouchers: VoucherDisplay[];
  allVouchers: VoucherDisplay[];
  claimedVouchers: Set<string>;
  onToggleClaim: (voucherId: string) => void;
}

type DealFilter = 'ALL' | 'SAVED' | Category;

export function DealsTab({
  recommendedVouchers,
  allVouchers,
  claimedVouchers,
  onToggleClaim,
}: DealsTabProps) {
  const [filter, setFilter] = useState<DealFilter>('ALL');

  const recommendedMap = useMemo(
    () => new Map(recommendedVouchers.map((v) => [v.voucher_id, v])),
    [recommendedVouchers],
  );

  const categories = useMemo(() => {
    const seen = new Set<Category>();
    for (const v of allVouchers) {
      seen.add(v.category);
    }
    return Array.from(seen);
  }, [allVouchers]);

  const savedCount = useMemo(
    () => allVouchers.filter((v) => claimedVouchers.has(v.voucher_id)).length,
    [allVouchers, claimedVouchers],
  );

  const groupedCatalog = useMemo(() => {
    const filtered = allVouchers
      .map((v) => recommendedMap.get(v.voucher_id) ?? v)
      .filter((v) => {
        if (filter === 'SAVED') return claimedVouchers.has(v.voucher_id);
        if (filter !== 'ALL') return v.category === filter;
        return !recommendedMap.has(v.voucher_id);
      });

    const groups = new Map<Category, VoucherDisplay[]>();
    for (const v of filtered) {
      const list = groups.get(v.category) ?? [];
      list.push(v);
      groups.set(v.category, list);
    }
    return Array.from(groups.entries());
  }, [allVouchers, claimedVouchers, filter, recommendedMap]);

  return (
    <div className="p-4 space-y-4 pb-6">
      {/* Compact Wallet Summary + Filter Bar */}
      <div className="bg-white rounded-2xl p-3.5 shadow-[0_1px_6px_rgba(20,20,30,0.03)] space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="size-8 rounded-xl bg-[#fdecf6] text-[#ad006c] flex items-center justify-center shrink-0">
              <Ticket className="size-4" />
            </span>
            <div>
              <h2 className="text-[14.5px] font-bold text-[#272732] leading-tight">
                MoMo Voucher Wallet
              </h2>
              <p className="text-[10.5px] text-[#7b7b87]">
                {allVouchers.length} active partner deals · organized by category
              </p>
            </div>
          </div>

          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#f7f7fa] text-[10.5px] font-bold text-[#454552] shrink-0">
            <Bookmark className="size-3 text-[#ad006c]" />
            {savedCount} saved
          </span>
        </div>

        {/* Category Filter Chips */}
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pt-0.5">
          <button
            type="button"
            onClick={() => setFilter('ALL')}
            className={`shrink-0 px-3 py-1 rounded-full text-[11px] font-semibold transition cursor-pointer ${
              filter === 'ALL'
                ? 'bg-[#ad006c] text-white'
                : 'bg-[#f5f5f8] text-[#5d5d6b] hover:bg-[#ececf2]'
            }`}
          >
            All ({allVouchers.length})
          </button>

          <button
            type="button"
            onClick={() => setFilter('SAVED')}
            className={`shrink-0 px-3 py-1 rounded-full text-[11px] font-semibold transition cursor-pointer ${
              filter === 'SAVED'
                ? 'bg-[#ad006c] text-white'
                : 'bg-[#f5f5f8] text-[#5d5d6b] hover:bg-[#ececf2]'
            }`}
          >
            Saved ({savedCount})
          </button>

          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setFilter(cat)}
              className={`shrink-0 px-3 py-1 rounded-full text-[11px] font-semibold transition cursor-pointer ${
                filter === cat
                  ? 'bg-[#ad006c] text-white'
                  : 'bg-[#f5f5f8] text-[#5d5d6b] hover:bg-[#ececf2]'
              }`}
            >
              {CATEGORY_STYLES[cat].shortLabel}
            </button>
          ))}
        </div>
      </div>

      {/* Matched to Your Spending (shown in All view) */}
      {filter === 'ALL' && recommendedVouchers.length > 0 && (
        <div className="space-y-2.5">
          <div className="flex items-center justify-between px-0.5">
            <div className="flex items-center gap-1.5">
              <Sparkles className="size-4 text-[#ad006c]" />
              <h3 className="text-[13.5px] font-bold text-[#262630]">
                Recommended for Your Budget
              </h3>
            </div>
            <span className="text-[10px] font-medium text-[#7b7b87]">
              Top flexible categories
            </span>
          </div>

          <div className="space-y-2.5">
            {recommendedVouchers.map((voucher) => (
              <VoucherTicket
                key={voucher.voucher_id}
                voucher={voucher}
                isAiPick
                isClaimed={claimedVouchers.has(voucher.voucher_id)}
                onToggleClaim={onToggleClaim}
              />
            ))}
          </div>
        </div>
      )}

      {/* Neatly Grouped Voucher Catalog with Category Logos */}
      {groupedCatalog.length === 0 ? (
        <div className="bg-white rounded-2xl p-6 text-center text-[12px] text-[#7b7b87] shadow-[0_1px_6px_rgba(20,20,30,0.03)]">
          {filter === 'SAVED'
            ? 'No vouchers saved yet. Tap Save on any deal to keep it here.'
            : 'No vouchers in this category.'}
        </div>
      ) : (
        <div className="space-y-4">
          {groupedCatalog.map(([category, items]) => (
            <div key={category} className="space-y-2">
              <div className="flex items-center justify-between px-0.5">
                <div className="flex items-center gap-2">
                  <CategoryBadgeIcon category={category} size="sm" />
                  <h3 className="text-[13px] font-bold text-[#262630]">{category}</h3>
                </div>
                <span className="text-[10px] text-[#7b7b87]">
                  {items.length === 1 ? '1 deal' : `${items.length} deals`}
                </span>
              </div>

              <div className="space-y-2">
                {items.map((voucher) => (
                  <VoucherTicket
                    key={voucher.voucher_id}
                    voucher={voucher}
                    isAiPick={recommendedMap.has(voucher.voucher_id)}
                    isClaimed={claimedVouchers.has(voucher.voucher_id)}
                    onToggleClaim={onToggleClaim}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
