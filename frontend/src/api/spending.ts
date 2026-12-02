import { toVoucherDisplay } from '../constants/voucherDisplay';
import { INITIAL_MOCK_TRANSACTIONS } from '../mocks/transactions';
import { MOCK_VOUCHERS } from '../mocks/vouchers';
import type {
  AdviceOut,
  AdviceResponse,
  Category,
  CategoryTotalOut,
  LabeledTransaction,
  PendingItemOut,
  TransactionDetailOut,
  TransactionIn,
  VoucherDisplay,
  VoucherOut,
} from '../types/domain';
import {
  buildLiveAdviceView,
  buildMockAdviceView,
  summarizeCategories,
} from './adviceMapper';
import { ApiError, requestJson, USE_MOCK_API } from './config';
import { runMockPipeline } from './mockPipeline';
import { getProfile, lookupMonthlyIncome, resetMockProfile } from './profile';

let mockTransactions: LabeledTransaction[] = cloneData(INITIAL_MOCK_TRANSACTIONS);
let mockUserMemory: Record<string, Category> = {
  BANK_970418_99110022: 'Housing & Rent',
  MOMO_USER_MINHANH: 'Personal transfer',
};
let adviceVariantIndex = 0;

function cloneData<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

export async function listTransactions(): Promise<LabeledTransaction[]> {
  if (!USE_MOCK_API) {
    return requestJson<LabeledTransaction[]>('/transactions');
  }
  return cloneData(mockTransactions);
}

export async function getTransactionDetail(
  transactionId: string,
): Promise<LabeledTransaction | null> {
  if (!USE_MOCK_API) {
    try {
      const detail = await requestJson<TransactionDetailOut>(
        `/transactions/${encodeURIComponent(transactionId)}`,
      );
      return detail.labeled;
    } catch {
      return null;
    }
  }

  const found = mockTransactions.find((item) => item.transaction.transaction_id === transactionId);
  if (!found) {
    return null;
  }
  return cloneData(found);
}

export async function submitTransaction(txn: TransactionIn): Promise<LabeledTransaction> {
  if (!USE_MOCK_API) {
    return requestJson<LabeledTransaction>('/transactions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(txn),
    });
  }

  const labeled = runMockPipeline(txn, mockUserMemory);
  mockTransactions = [labeled, ...mockTransactions];
  return cloneData(labeled);
}

export async function listPending(): Promise<PendingItemOut[]> {
  if (!USE_MOCK_API) {
    return requestJson<PendingItemOut[]>('/pending');
  }

  return mockTransactions
    .filter((item) => item.state === 'UNCLASSIFIED')
    .map((item) => {
      let buttons: Category[] = ['Food & Drink', 'Shopping', 'Personal transfer'];
      if (item.decision && item.decision.suggested_buttons.length > 0) {
        buttons = item.decision.suggested_buttons;
      }

      return {
        labeled: cloneData(item),
        suggested_buttons: buttons,
        receiver_sender_count: 0,
      };
    });
}

export async function submitUserLabel(
  transactionId: string,
  category: Category,
): Promise<LabeledTransaction[]> {
  if (!USE_MOCK_API) {
    await requestJson<LabeledTransaction>('/labels', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ transaction_id: transactionId, category }),
    });
    return listTransactions();
  }

  const target = mockTransactions.find((t) => t.transaction.transaction_id === transactionId);
  if (target) {
    mockUserMemory[target.transaction.receiver.receiver_id] = category;
    mockTransactions = mockTransactions.map((entry) => {
      if (entry.transaction.transaction_id !== transactionId) {
        return entry;
      }
      return {
        ...entry,
        state: 'USER_LABELED',
        category,
        is_suggested: false,
        source: 'user',
        ai_status: 'OK',
        decision: null,
      };
    });
  }

  return cloneData(mockTransactions);
}

export async function listSpendingSummary(): Promise<CategoryTotalOut[]> {
  if (!USE_MOCK_API) {
    return requestJson<CategoryTotalOut[]>('/summary');
  }
  return summarizeCategories(mockTransactions);
}

export async function listVouchers(): Promise<VoucherDisplay[]> {
  if (!USE_MOCK_API) {
    const rawVouchers = await requestJson<VoucherOut[]>('/vouchers');
    return rawVouchers.map(toVoucherDisplay);
  }
  return MOCK_VOUCHERS.map(toVoucherDisplay);
}

export async function getSpendingAdvice(
  refresh = false,
  month?: string,
): Promise<AdviceResponse> {
  if (!USE_MOCK_API) {
    const [summary, profile, transactions] = await Promise.all([
      listSpendingSummary(),
      getProfile(),
      listTransactions(),
    ]);

    const advicePath = month ? `/advice?month=${encodeURIComponent(month)}` : '/advice';
    try {
      const adviceOut = await requestJson<AdviceOut>(advicePath, { method: 'POST' });
      return buildLiveAdviceView(adviceOut, summary, profile, transactions);
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) {
        const emptyAdvice: AdviceOut = {
          status: 'not_enough_data',
          table: [],
          cut_categories: [],
          advice: null,
          management_tips: [],
          vouchers: [],
        };
        const fallbackView = buildLiveAdviceView(emptyAdvice, summary, profile, transactions);
        return {
          ...fallbackView,
          status: 'ai_unavailable',
          message: err.message,
        };
      }
      throw err;
    }
  }

  const monthlyIncome = await lookupMonthlyIncome();
  if (refresh) {
    adviceVariantIndex += 1;
  }
  return buildMockAdviceView(mockTransactions, monthlyIncome, adviceVariantIndex);
}

export async function resetDemoSession(): Promise<LabeledTransaction[]> {
  if (!USE_MOCK_API) {
    await requestJson<void>('/reset', { method: 'POST' });
    return listTransactions();
  }

  mockTransactions = cloneData(INITIAL_MOCK_TRANSACTIONS);
  mockUserMemory = {
    BANK_970418_99110022: 'Housing & Rent',
    MOMO_USER_MINHANH: 'Personal transfer',
  };
  adviceVariantIndex = 0;
  resetMockProfile();
  return cloneData(mockTransactions);
}

export function getSavedUserMemoryCount(): number {
  return Object.keys(mockUserMemory).length;
}
