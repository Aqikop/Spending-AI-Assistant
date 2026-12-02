import { useMemo, useState } from 'react';
import { Bookmark, Check, Sparkles, Ticket } from 'lucide-react';
import { CATEGORY_STYLES } from '../constants/categories';
import type { Category, VoucherDisplay, VoucherTheme } from '../types/domain';

interface DealsTabProps {
  recommendedVouchers: VoucherDisplay[];
  allVouchers: VoucherDisplay[];
  claimedVouchers: Set<string>;
  onToggleClaim: (voucherId: string) => void;
}

const THEME_ACCENTS: Record<
  VoucherTheme,
  { stripBg: string; badgeBg: string; badgeText: string; headline: string }
> = {
  blue: {
    stripBg: 'bg-[#eef6ff]',
    badgeBg: 'bg-[#e3f0ff]',
    badgeText: 'text-[#1c64a8]',
    headline: 'text-[#165997]',
  },
  purple: {
    stripBg: 'bg-[#f4ecff]',
    badgeBg: 'bg-[#ede1ff]',
    badgeText: 'text-[#6c3fa1]',
    headline: 'text-[#5b328a]',
  },
  pink: {
    stripBg: 'bg-[#fdecf6]',
    badgeBg: 'bg-[#fad9ec]',
    badgeText: 'text-[#a40066]',
    headline: 'text-[#8d0057]',
  },
  amber: {
    stripBg: 'bg-[#fff5ea]',
    badgeBg: 'bg-[#fde8d2]',
    badgeText: 'text-[#b2560b]',
    headline: 'text-[#9b4807]',
  },
};

type DealFilter = 'ALL' | 'SAVED' | Category;

interface VoucherTicketProps {
  voucher: VoucherDisplay;
  isClaimed: boolean;
  isAiPick?: boolean;
  onToggleClaim: (voucherId: string) => void;
}

function VoucherTicket({
  voucher,
  isClaimed,
  isAiPick = false,
  onToggleClaim,
}: VoucherTicketProps) {
  const accent = THEME_ACCENTS[voucher.theme] ?? THEME_ACCENTS.pink;
  const buttonStyle = isClaimed
    ? 'bg-[#edf9f0] text-[#12a850] border border-[#cdeed7]'
    : 'bg-[#ad006c] text-white hover:bg-[#93005b]';

  return (
    <div className="bg-white rounded-2xl border border-[#ececf2] shadow-[0_1px_6px_rgba(20,20,30,0.03)] overflow-hidden">
      <div className={`${accent.stripBg} px-3.5 py-2.5 flex items-center justify-between gap-2`}>
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 flex-wrap">
            <span
              className={`px-2 py-0.5 rounded-md text-[9.5px] font-bold uppercase tracking-wide ${accent.badgeBg} ${accent.badgeText}`}
            >
              {voucher.category}
            </span>
            {isAiPick && (
              <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-md bg-white/85 text-[#ad006c] text-[9.5px] font-bold">
                <Sparkles className="size-2.5" /> AI Match
              </span>
            )}
          </div>
          <p className={`text-[15.5px] font-extrabold leading-snug mt-1 ${accent.headline}`}>
            {voucher.headline}
          </p>
        </div>

        <button
          type="button"
          onClick={() => onToggleClaim(voucher.voucher_id)}
          className={`shrink-0 px-3 py-1.5 rounded-full text-[11px] font-bold inline-flex items-center gap-1 transition cursor-pointer ${buttonStyle}`}
        >
          {isClaimed ? (
            <>
              <Check className="size-3" /> Saved
            </>
          ) : (
            'Save'
          )}
        </button>
      </div>

      <div className="px-3.5 py-2.5 space-y-1">
        <p className="text-[11.5px] font-semibold text-[#2d2d38]">{voucher.subtitle}</p>
        <p className="text-[11px] text-[#6d6d7a]">
          {voucher.subline}
          {voucher.why ? ` · ${voucher.why}` : ''}
        </p>
      </div>
    </div>
  );
}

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

      {/* Neatly Grouped Voucher Catalog */}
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
                <div className="flex items-center gap-1.5">
                  <span
                    className="size-2 rounded-full"
                    style={{ backgroundColor: CATEGORY_STYLES[category].barColor }}
                  />
                  <h3 className="text-[13px] font-bold text-[#262630]">{category}</h3>
                </div>
                <span className="text-[10px] text-[#7b7b87]">{items.length} deals</span>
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
