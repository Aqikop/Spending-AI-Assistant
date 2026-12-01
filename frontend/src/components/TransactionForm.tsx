import { BookUser, ChevronDown, Eye, EyeOff } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { formatVnd } from '../constants/categories';
import type { Category, MccOut, MerchantOut, TransactionIn } from '../types/domain';
import {
  buildTransactionPayload,
  getStoredBusinessType,
  resolveSelectedRecipient,
} from '../utils/transactionForm';
import { BusinessTypePickerSheet } from './BusinessTypePickerSheet';
import { RecipientPickerSheet } from './RecipientPickerSheet';

interface TransactionFormProps {
  userId: string;
  walletBalance: number;
  merchants: MerchantOut[];
  mccList: MccOut[];
  submitting: boolean;
  errorMsg: string | null;
  onClearError: () => void;
  onSubmitTransaction: (txn: TransactionIn, chosenBusinessType: Category | '') => Promise<void>;
}

const MIN_TRANSACTION_AMOUNT = 5000;
const PRESET_AMOUNTS = [25000, 45000, 80000, 150000, 250000];

function getContinueButtonLabel(submitting: boolean): string {
  if (submitting) {
    return 'Processing...';
  }
  return 'Continue';
}

function formatThousandsDots(digits: string): string {
  if (!digits) {
    return '';
  }
  return digits.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

export function TransactionForm({
  userId,
  walletBalance,
  merchants,
  mccList,
  submitting,
  errorMsg,
  onClearError,
  onSubmitTransaction,
}: TransactionFormProps) {
  const [balanceHidden, setBalanceHidden] = useState(false);
  const [selectedRecipient, setSelectedRecipient] = useState('');
  const [customRecipientName, setCustomRecipientName] = useState('');
  const [selectedBusinessType, setSelectedBusinessType] = useState<Category | ''>('');
  const [amountInput, setAmountInput] = useState('');
  const [messageInput, setMessageInput] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);
  const [recipientSheetOpen, setRecipientSheetOpen] = useState(false);
  const [businessSheetOpen, setBusinessSheetOpen] = useState(false);

  const resolved = resolveSelectedRecipient(
    selectedRecipient,
    customRecipientName,
    merchants,
    selectedBusinessType,
  );
  const hasRecipient = selectedRecipient.length > 0 && resolved.displayName.length > 0;
  const parsedAmount = Number.parseInt(amountInput.replace(/\D/g, ''), 10);
  const displayError = validationError ?? errorMsg;

  let balanceText = formatVnd(walletBalance);
  if (balanceHidden) {
    balanceText = '••• ••• đ';
  }

  let recipientBarText = 'Select or enter recipient';
  let recipientTextClass = 'text-[#9c9ca8]';
  if (hasRecipient) {
    recipientBarText = resolved.displayName;
    recipientTextClass = 'text-[#24242c] font-semibold';
  }

  let businessBarText = 'Select business type (optional)';
  let businessBarTextClass = 'text-[#9c9ca8]';
  if (selectedBusinessType) {
    businessBarText = selectedBusinessType;
    businessBarTextClass = 'text-[#24242c] font-semibold';
  }

  function handleSelectRecipient(nextValue: string, customName?: string) {
    setSelectedRecipient(nextValue);
    if (customName !== undefined) {
      setCustomRecipientName(customName);
    } else if (nextValue !== '__custom__') {
      setCustomRecipientName('');
    }
    setSelectedBusinessType(getStoredBusinessType(nextValue, merchants));
    setValidationError(null);
    onClearError();
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setValidationError(null);
    onClearError();

    if (!hasRecipient) {
      setValidationError('Please select or enter a recipient.');
      return;
    }
    if (!Number.isFinite(parsedAmount) || parsedAmount < MIN_TRANSACTION_AMOUNT) {
      setValidationError('Minimum transaction amount is 5.000đ.');
      return;
    }

    const txn = buildTransactionPayload(
      userId,
      parsedAmount,
      messageInput,
      selectedBusinessType,
      mccList,
      resolved,
    );
    await onSubmitTransaction(txn, selectedBusinessType);
  }

  return (
    <>
      <form onSubmit={handleSubmit} className="flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto momo-scroll p-4 space-y-4">
          {/* Source Account Card */}
          <div className="rounded-2xl bg-white border border-[#ececf3] px-4 py-3 shadow-[0_2px_10px_rgba(20,20,30,0.03)] flex items-center justify-between gap-3">
            <div className="space-y-1">
              <p className="text-[11px] font-medium text-[#7b7b87]">Source account</p>
              <p className="text-[12px] font-semibold text-[#353540]">Balance</p>
            </div>
            <div className="flex items-center gap-2.5">
              <div className="text-right space-y-1">
                <span className="inline-block px-2 py-0.5 rounded-md bg-[#fdecf6] text-[#ad006c] text-[11px] font-bold">
                  {userId}
                </span>
                <p className="text-[13px] font-bold text-[#24242c]">{balanceText}</p>
              </div>
              <button
                type="button"
                onClick={() => setBalanceHidden((prev) => !prev)}
                aria-label="Toggle balance visibility"
                className="p-1.5 rounded-full hover:bg-[#f5f6f8] text-[#7b7b87] cursor-pointer"
              >
                {balanceHidden ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
              </button>
            </div>
          </div>

          {/* Section 1: Recipient Information */}
          <div className="space-y-2">
            <h2 className="text-[14px] font-bold text-[#24242c] px-0.5">Recipient information</h2>

            <button
              type="button"
              onClick={() => setRecipientSheetOpen(true)}
              className="w-full rounded-2xl bg-white border border-[#e6e7ee] hover:border-[#d3a7c1] px-4 py-3 flex items-center justify-between gap-3 text-left transition cursor-pointer"
            >
              <div className="min-w-0">
                <p className="text-[11px] text-[#7b7b87]">Recipient</p>
                <p className={`text-[13px] truncate mt-0.5 ${recipientTextClass}`}>
                  {recipientBarText}
                </p>
              </div>
              <BookUser className="size-4.5 text-[#ad006c] shrink-0" />
            </button>
          </div>

          {/* Section 2: Transaction Details */}
          <div className="space-y-2.5">
            <h2 className="text-[14px] font-bold text-[#24242c] px-0.5">Transaction details</h2>

            {/* Amount Bar with right VND box */}
            <div className="rounded-2xl bg-white border border-[#e6e7ee] focus-within:border-[#ad006c] overflow-hidden flex items-stretch transition">
              <div className="flex-1 px-4 py-2.5">
                <label htmlFor="amount-input" className="block text-[11px] text-[#7b7b87]">
                  Amount (Min 5.000đ)
                </label>
                <input
                  id="amount-input"
                  type="text"
                  inputMode="numeric"
                  value={formatThousandsDots(amountInput)}
                  onChange={(e) => {
                    const digits = e.target.value.replace(/\D/g, '').replace(/^0+(?=\d)/, '');
                    setAmountInput(digits);
                    setValidationError(null);
                  }}
                  placeholder="Enter amount (min 5.000đ)"
                  className="w-full mt-0.5 text-[14px] font-semibold text-[#24242c] placeholder:text-[#9c9ca8] outline-none bg-transparent"
                />
              </div>
              <div className="w-[74px] bg-[#f7f8fa] border-l border-[#ececf3] flex items-center justify-center text-[13px] font-bold text-[#353540]">
                VND
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5 px-0.5">
              {PRESET_AMOUNTS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => {
                    setAmountInput(String(preset));
                    setValidationError(null);
                  }}
                  className="px-2.5 py-1 rounded-full bg-white border border-[#e6e7ee] hover:border-[#ad006c] hover:text-[#ad006c] text-[10.5px] font-semibold text-[#4b4b58] transition cursor-pointer"
                >
                  {formatVnd(preset)}
                </button>
              ))}
            </div>

            {/* Message Bar */}
            <div className="rounded-2xl bg-white border border-[#e6e7ee] focus-within:border-[#ad006c] px-4 py-2.5 transition">
              <label htmlFor="message-input" className="block text-[11px] text-[#7b7b87]">
                Message (Optional)
              </label>
              <input
                id="message-input"
                type="text"
                value={messageInput}
                onChange={(e) => setMessageInput(e.target.value)}
                placeholder="TRAN MINH TRAC chuyen tien"
                className="w-full mt-0.5 text-[13px] text-[#24242c] placeholder:text-[#9c9ca8] outline-none bg-transparent"
              />
            </div>

            {/* Business Type Selector Bar (always editable) */}
            <button
              type="button"
              onClick={() => setBusinessSheetOpen(true)}
              className="w-full rounded-2xl bg-white border border-[#e6e7ee] hover:border-[#d3a7c1] px-4 py-3 flex items-center justify-between gap-3 text-left transition cursor-pointer"
            >
              <div className="min-w-0">
                <p className="text-[11px] text-[#7b7b87]">Business type</p>
                <p className={`text-[13px] truncate mt-0.5 ${businessBarTextClass}`}>
                  {businessBarText}
                </p>
              </div>
              <ChevronDown className="size-4 text-[#7b7b87] shrink-0" />
            </button>
          </div>

          {displayError && (
            <div className="rounded-xl bg-[#fff0f2] border border-[#f5c2ca] px-3.5 py-2.5 text-[11.5px] font-medium text-[#b82538]">
              {displayError}
            </div>
          )}
        </div>

        {/* Sticky Bottom Continue Button */}
        <div className="shrink-0 bg-white border-t border-[#ececf1] px-4 py-3">
          <button
            type="submit"
            disabled={submitting}
            className="w-full h-11 rounded-full bg-[#ad006c] hover:bg-[#93005b] text-white text-[14px] font-bold shadow-sm transition cursor-pointer disabled:opacity-60"
          >
            {getContinueButtonLabel(submitting)}
          </button>
        </div>
      </form>

      <RecipientPickerSheet
        open={recipientSheetOpen}
        merchants={merchants}
        selectedValue={selectedRecipient}
        onSelect={handleSelectRecipient}
        onClose={() => setRecipientSheetOpen(false)}
      />

      <BusinessTypePickerSheet
        open={businessSheetOpen}
        selectedCategory={selectedBusinessType}
        onSelect={(category) => setSelectedBusinessType(category)}
        onClose={() => setBusinessSheetOpen(false)}
      />
    </>
  );
}
