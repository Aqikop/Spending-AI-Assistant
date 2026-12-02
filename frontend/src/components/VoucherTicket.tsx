import { Check, Sparkles } from 'lucide-react';
import type { VoucherDisplay, VoucherTheme } from '../types/domain';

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

export interface VoucherTicketProps {
  voucher: VoucherDisplay;
  isClaimed: boolean;
  isAiPick?: boolean;
  onToggleClaim: (voucherId: string) => void;
}

export function VoucherTicket({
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
