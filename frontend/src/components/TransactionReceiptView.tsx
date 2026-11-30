import { Check, CheckCircle2, HelpCircle, Home, RotateCcw, Sparkles } from 'lucide-react';
import {
  ALLOWED_CATEGORIES,
  CATEGORY_STYLES,
  formatTxTime,
  formatVnd,
} from '../constants/categories';
import type { Category, LabeledTransaction, MccOut } from '../types/domain';

interface TransactionReceiptViewProps {
  result: LabeledTransaction;
  mccList: MccOut[];
  chosenBusinessType?: Category | '';
  onQuickSelectCategory: (transactionId: string, category: Category) => Promise<void>;
  savingCategory: boolean;
  onNewTransfer: () => void;
  onBackHome: () => void;
}

interface ReceiptStatusBanner {
  cardClass: string;
  title: string;
  subtitle: string;
  iconKind: 'help' | 'check' | 'sparkles';
  iconClass: string;
}

function getReceiptStatusBanner(result: LabeledTransaction): ReceiptStatusBanner {
  if (result.state === 'UNCLASSIFIED' || result.category === null) {
    return {
      cardClass: 'bg-[#fff3f8] border-[#f6cde0]',
      title: 'Not sure what this transaction is for',
      subtitle: 'Pick a category below now, or label it later on the Home screen.',
      iconKind: 'help',
      iconClass: 'text-[#ad006c]',
    };
  }
  if (result.is_suggested) {
    return {
      cardClass: 'bg-[#fff7e8] border-[#f5dca6]',
      title: `Suggested: ${result.category}`,
      subtitle: 'Does this look right? You can confirm or pick another category below.',
      iconKind: 'sparkles',
      iconClass: 'text-[#c26e00]',
    };
  }
  if (result.state === 'USER_LABELED') {
    return {
      cardClass: 'bg-[#eefaf3] border-[#c4ebd3]',
      title: `Category: ${result.category}`,
      subtitle: 'Confirmed by you and saved to your memory.',
      iconKind: 'check',
      iconClass: 'text-[#12a850]',
    };
  }
  return {
    cardClass: 'bg-[#f4f9ff] border-[#d3e6fb]',
    title: `Category: ${result.category}`,
    subtitle: 'Automatically categorized for your monthly spending.',
    iconKind: 'sparkles',
    iconClass: 'text-[#268ad7]',
  };
}

function renderStatusIcon(iconKind: ReceiptStatusBanner['iconKind'], iconClass: string) {
  if (iconKind === 'help') {
    return <HelpCircle className={`size-4 mt-0.5 shrink-0 ${iconClass}`} />;
  }
  if (iconKind === 'check') {
    return <Check className={`size-4 mt-0.5 shrink-0 ${iconClass}`} />;
  }
  return <Sparkles className={`size-4 mt-0.5 shrink-0 ${iconClass}`} />;
}

function getBusinessTypeLabel(
  mccCode: string | null,
  mccList: MccOut[],
  chosenBusinessType?: Category | '',
): string {
  if (chosenBusinessType) {
    return chosenBusinessType;
  }
  if (!mccCode) {
    return 'Not specified';
  }
  const found = mccList.find((item) => item.mcc === mccCode);
  if (found) {
    return found.category;
  }
  return 'Business category';
}

function getChannelLabel(channel: string): string {
  if (channel === 'MOMO_MERCHANT') {
    return 'MoMo Merchant';
  }
  if (channel === 'VIETQR_MERCHANT') {
    return 'VietQR Merchant';
  }
  if (channel === 'VIETQR_P2P') {
    return 'VietQR Transfer';
  }
  return 'MoMo Transfer';
}

function getNoteDisplay(rawMessage: string): string {
  const trimmed = rawMessage.trim();
  if (!trimmed) {
    return 'No message';
  }
  return trimmed;
}

export function TransactionReceiptView({
  result,
  mccList,
  chosenBusinessType,
  onQuickSelectCategory,
  savingCategory,
  onNewTransfer,
  onBackHome,
}: TransactionReceiptViewProps) {
  const { transaction } = result;
  const banner = getReceiptStatusBanner(result);
  const businessTypeText = getBusinessTypeLabel(
    transaction.receiver.mcc,
    mccList,
    chosenBusinessType,
  );
  const noteText = getNoteDisplay(transaction.context.transfer_message);
  const showQuickPicker =
    result.state === 'UNCLASSIFIED' || result.category === null || Boolean(result.is_suggested);

  return (
    <div className="flex-1 overflow-y-auto momo-scroll p-4 space-y-4">
      {/* Success Hero */}
      <div className="rounded-2xl bg-white p-5 text-center shadow-[0_2px_10px_rgba(20,20,30,0.04)]">
        <div className="mx-auto size-12 rounded-full bg-[#eefaf3] text-[#12a850] flex items-center justify-center">
          <CheckCircle2 className="size-7" />
        </div>
        <p className="mt-2.5 text-[12px] font-bold uppercase tracking-wide text-[#12a850]">
          Transaction Successful
        </p>
        <p className="mt-1 text-[26px] font-extrabold text-[#24242c] tracking-tight">
          {formatVnd(transaction.amount, true, 'OUT')}
        </p>
        <p className="mt-0.5 text-[11px] text-[#7b7b87]">{formatTxTime(transaction.timestamp)}</p>
      </div>

      {/* Transaction Details */}
      <div className="rounded-2xl bg-white p-4 space-y-2.5 text-[12px] shadow-[0_2px_10px_rgba(20,20,30,0.04)]">
        <h3 className="text-[13px] font-bold text-[#24242c]">Transaction Information</h3>
        <div className="flex items-start justify-between gap-3 pt-1 border-t border-[#f2f2f7]">
          <span className="text-[#8a8a96] shrink-0">Recipient</span>
          <span className="font-semibold text-[#24242c] text-right">
            {transaction.receiver.display_name}
          </span>
        </div>
        <div className="flex items-start justify-between gap-3">
          <span className="text-[#8a8a96] shrink-0">Channel</span>
          <span className="font-medium text-[#353540] text-right">
            {getChannelLabel(transaction.channel)}
          </span>
        </div>
        <div className="flex items-start justify-between gap-3">
          <span className="text-[#8a8a96] shrink-0">Business Type</span>
          <span className="font-medium text-[#353540] text-right">{businessTypeText}</span>
        </div>
        <div className="flex items-start justify-between gap-3">
          <span className="text-[#8a8a96] shrink-0">Message</span>
          <span className="font-medium text-[#353540] text-right">{noteText}</span>
        </div>
        <div className="flex items-start justify-between gap-3">
          <span className="text-[#8a8a96] shrink-0">Transaction ID</span>
          <span className="font-mono text-[10.5px] text-[#6d6d7a] text-right">
            {transaction.transaction_id}
          </span>
        </div>
      </div>

      {/* Spending Category Status */}
      <div className={`rounded-2xl border p-3.5 space-y-3 ${banner.cardClass}`}>
        <div className="flex items-start gap-2.5">
          {renderStatusIcon(banner.iconKind, banner.iconClass)}
          <div>
            <p className="text-[12.5px] font-bold text-[#24242c]">{banner.title}</p>
            <p className="text-[11px] text-[#595966] mt-0.5 leading-snug">{banner.subtitle}</p>
          </div>
        </div>

        {showQuickPicker && (
          <div className="pt-2 border-t border-black/5 space-y-2">
            <p className="text-[11px] font-bold text-[#353540]">Quick category picker</p>
            <div className="grid grid-cols-2 gap-1.5">
              {ALLOWED_CATEGORIES.map((cat) => {
                const isSelected = result.category === cat;
                const style = CATEGORY_STYLES[cat];
                let buttonClass = 'bg-white border-[#e6e7ee] text-[#353540] hover:bg-[#fcf8fb]';
                if (isSelected) {
                  buttonClass = 'bg-[#fdecf6] border-[#ad006c] text-[#8d0057]';
                }
                return (
                  <button
                    key={cat}
                    type="button"
                    disabled={savingCategory}
                    onClick={() => void onQuickSelectCategory(transaction.transaction_id, cat)}
                    className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border text-left text-[11px] font-semibold transition cursor-pointer ${buttonClass}`}
                  >
                    <span
                      className="size-2 rounded-full shrink-0"
                      style={{ backgroundColor: style.barColor }}
                    />
                    <span className="truncate">{cat}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* Bottom Actions */}
      <div className="space-y-2 pt-1 pb-4">
        <button
          type="button"
          onClick={onBackHome}
          className="w-full h-11 rounded-full bg-[#ad006c] hover:bg-[#93005b] text-white text-[13px] font-bold flex items-center justify-center gap-2 shadow-sm transition cursor-pointer"
        >
          <Home className="size-4" />
          Back to Home
        </button>

        <button
          type="button"
          onClick={onNewTransfer}
          className="w-full h-10 rounded-full bg-white border border-[#e3e4ec] hover:bg-[#f7f8fa] text-[#353540] text-[12px] font-semibold flex items-center justify-center gap-2 transition cursor-pointer"
        >
          <RotateCcw className="size-3.5" />
          Make Another Transaction
        </button>
      </div>
    </div>
  );
}
