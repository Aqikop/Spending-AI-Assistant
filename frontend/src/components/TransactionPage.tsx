import { useEffect, useState } from 'react';
import { ArrowLeft, Home } from 'lucide-react';
import { listMccCodes, listMerchants } from '../api/catalog';
import { SEED_MCC_CODES, SEED_MERCHANTS } from '../constants/catalog';
import type {
  Category,
  LabeledTransaction,
  MccOut,
  MerchantOut,
  TransactionIn,
} from '../types/domain';
import { TransactionForm } from './TransactionForm';
import { TransactionReceiptView } from './TransactionReceiptView';

interface TransactionPageProps {
  userId: string;
  walletBalance: number;
  onSubmitTransaction: (txn: TransactionIn) => Promise<LabeledTransaction>;
  onQuickSelectCategory: (
    transactionId: string,
    category: Category,
  ) => Promise<LabeledTransaction | null>;
  onClose: () => void;
}

export function TransactionPage({
  userId,
  walletBalance,
  onSubmitTransaction,
  onQuickSelectCategory,
  onClose,
}: TransactionPageProps) {
  const [merchants, setMerchants] = useState<MerchantOut[]>(SEED_MERCHANTS);
  const [mccList, setMccList] = useState<MccOut[]>(SEED_MCC_CODES);
  const [submitting, setSubmitting] = useState(false);
  const [savingCategory, setSavingCategory] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<LabeledTransaction | null>(null);
  const [chosenBusinessType, setChosenBusinessType] = useState<Category | ''>('');

  useEffect(() => {
    let active = true;
    async function loadCatalog() {
      try {
        const [loadedMerchants, loadedMcc] = await Promise.all([
          listMerchants(),
          listMccCodes(),
        ]);
        if (!active) return;
        if (loadedMerchants.length > 0) setMerchants(loadedMerchants);
        if (loadedMcc.length > 0) setMccList(loadedMcc);
      } catch {
        // Keep bundled seed catalog fallback if catalog API is unavailable
      }
    }
    void loadCatalog();
    return () => {
      active = false;
    };
  }, []);

  async function handleFormSubmit(txn: TransactionIn, businessType: Category | '') {
    setErrorMsg(null);
    setSubmitting(true);
    try {
      const labeled = await onSubmitTransaction(txn);
      setChosenBusinessType(businessType);
      setReceipt(labeled);
    } catch (err) {
      if (err instanceof Error) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('Unable to complete transaction right now.');
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReceiptCategoryPick(transactionId: string, category: Category) {
    setSavingCategory(true);
    try {
      const updated = await onQuickSelectCategory(transactionId, category);
      if (updated) {
        setReceipt(updated);
      }
    } finally {
      setSavingCategory(false);
    }
  }

  let headerTitle = 'Transfer';
  if (receipt) {
    headerTitle = 'Payment Receipt';
  }

  return (
    <div className="absolute top-[36px] inset-x-0 bottom-0 z-30 bg-[#f5f6f8] flex flex-col animate-[fadeIn_0.15s_ease-out]">
      <div className="bg-[#ad006c] px-4 py-3 text-white flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={onClose}
            aria-label="Back to Home"
            className="size-8 rounded-full bg-white/15 hover:bg-white/25 flex items-center justify-center cursor-pointer"
          >
            <ArrowLeft className="size-4" />
          </button>
          <h1 className="text-[16px] font-bold leading-tight">{headerTitle}</h1>
        </div>

        <button
          type="button"
          onClick={onClose}
          aria-label="Go to Home"
          className="size-8 rounded-full bg-white/15 hover:bg-white/25 flex items-center justify-center cursor-pointer"
        >
          <Home className="size-4" />
        </button>
      </div>

      {receipt ? (
        <TransactionReceiptView
          result={receipt}
          mccList={mccList}
          chosenBusinessType={chosenBusinessType}
          onQuickSelectCategory={handleReceiptCategoryPick}
          savingCategory={savingCategory}
          onNewTransfer={() => {
            setReceipt(null);
            setChosenBusinessType('');
            setErrorMsg(null);
          }}
          onBackHome={onClose}
        />
      ) : (
        <TransactionForm
          userId={userId}
          walletBalance={walletBalance}
          merchants={merchants}
          mccList={mccList}
          submitting={submitting}
          errorMsg={errorMsg}
          onClearError={() => setErrorMsg(null)}
          onSubmitTransaction={handleFormSubmit}
        />
      )}
    </div>
  );
}
