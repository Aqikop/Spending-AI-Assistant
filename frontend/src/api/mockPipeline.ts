import {
  MOCK_RECEIVER_OUTCOMES,
  SEED_MCC_CODES,
  SEED_MERCHANTS,
} from '../constants/catalog';
import type { Category, LabeledTransaction, TransactionIn } from '../types/domain';

function buildLookupResult(txn: TransactionIn, category: Category): LabeledTransaction {
  return {
    transaction: txn,
    state: 'AUTO_LABELED',
    category,
    is_suggested: false,
    source: 'lookup',
    ai_status: 'OK',
    decision: null,
  };
}

function buildMemoryResult(txn: TransactionIn, category: Category): LabeledTransaction {
  return {
    transaction: txn,
    state: 'AUTO_LABELED',
    category,
    is_suggested: false,
    source: 'memory',
    ai_status: 'OK',
    decision: null,
  };
}

/**
 * Offline mock simulation mirroring the backend chain order:
 * 1) RouterHandler (merchant_id, then mcc)
 * 2) UserMemoryHandler (receiver_id memory)
 * 3) Mock AI + Policy Guard (seed receiver crowd behavior, else UNCLASSIFIED)
 */
export function runMockPipeline(
  txn: TransactionIn,
  userMemory: Record<string, Category>,
): LabeledTransaction {
  const { merchant_id, mcc, receiver_id } = txn.receiver;

  if (merchant_id) {
    const merchant = SEED_MERCHANTS.find((m) => m.merchant_id === merchant_id);
    if (merchant) {
      return buildLookupResult(txn, merchant.category);
    }
  }

  if (mcc) {
    const mccEntry = SEED_MCC_CODES.find((c) => c.mcc === mcc);
    if (mccEntry) {
      return buildLookupResult(txn, mccEntry.category);
    }
  }

  const rememberedCategory = userMemory[receiver_id];
  if (rememberedCategory) {
    return buildMemoryResult(txn, rememberedCategory);
  }

  const preset = MOCK_RECEIVER_OUTCOMES[receiver_id];
  if (preset) {
    let action: 'AUTO_LABELED' | 'SUGGESTED' | 'UNCLASSIFIED' = 'UNCLASSIFIED';
    let confidence: 'high' | 'medium' | 'low' = 'low';

    if (preset.state === 'AUTO_LABELED' && preset.isSuggested) {
      action = 'SUGGESTED';
      confidence = 'medium';
    } else if (preset.state === 'AUTO_LABELED') {
      action = 'AUTO_LABELED';
      confidence = 'high';
    }

    return {
      transaction: txn,
      state: preset.state,
      category: preset.category,
      is_suggested: preset.isSuggested,
      source: 'AI',
      ai_status: 'OK',
      decision: {
        transaction_id: txn.transaction_id,
        category: preset.category,
        confidence,
        action,
        suggested_buttons: preset.suggestedButtons,
      },
    };
  }

  return {
    transaction: txn,
    state: 'UNCLASSIFIED',
    category: null,
    is_suggested: false,
    source: 'AI',
    ai_status: 'OK',
    decision: {
      transaction_id: txn.transaction_id,
      category: null,
      confidence: 'low',
      action: 'UNCLASSIFIED',
      suggested_buttons: ['Food & Drink', 'Shopping', 'Personal transfer'],
    },
  };
}
