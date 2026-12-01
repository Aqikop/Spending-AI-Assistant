import { VIETQR_DEMO_SHOPS } from '../constants/catalog';
import type {
  Category,
  MccOut,
  MerchantOut,
  PaymentChannel,
  TransactionIn,
} from '../types/domain';

export interface ResolvedRecipient {
  receiverId: string;
  displayName: string;
  merchantId: string | null;
  channel: PaymentChannel;
  accountTypeHint: 'MERCHANT' | 'PERSONAL';
}

export function formatVnIsoTimestamp(date = new Date()): string {
  const vnDate = new Date(date.getTime() + 7 * 60 * 60 * 1000);
  const year = vnDate.getUTCFullYear();
  const month = String(vnDate.getUTCMonth() + 1).padStart(2, '0');
  const day = String(vnDate.getUTCDate()).padStart(2, '0');
  const hours = String(vnDate.getUTCHours()).padStart(2, '0');
  const mins = String(vnDate.getUTCMinutes()).padStart(2, '0');
  const secs = String(vnDate.getUTCSeconds()).padStart(2, '0');
  return `${year}-${month}-${day}T${hours}:${mins}:${secs}+07:00`;
}

export function buildTransactionId(date = new Date()): string {
  const vnDate = new Date(date.getTime() + 7 * 60 * 60 * 1000);
  const y = vnDate.getUTCFullYear();
  const m = String(vnDate.getUTCMonth() + 1).padStart(2, '0');
  const d = String(vnDate.getUTCDate()).padStart(2, '0');
  const suffix = String(Date.now()).slice(-6);
  return `TXN_${y}${m}${d}_${suffix}`;
}

export function buildCustomReceiverId(name: string): string {
  const slug = name
    .trim()
    .toUpperCase()
    .replace(/[^A-Z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
  if (!slug) {
    return 'VIETQR_CUSTOM_SHOP';
  }
  return `VIETQR_CUSTOM_${slug.slice(0, 20)}`;
}

export function getStoredBusinessType(
  selection: string,
  merchants: MerchantOut[],
): Category | '' {
  if (selection.startsWith('merchant:')) {
    const merchantId = selection.slice('merchant:'.length);
    const merchant = merchants.find((m) => m.merchant_id === merchantId);
    if (merchant) {
      return merchant.category;
    }
  }
  return '';
}

function findMccForCategory(category: Category | '', mccList: MccOut[]): string | null {
  if (!category) {
    return null;
  }
  const matched = mccList.find((entry) => entry.category === category);
  if (matched) {
    return matched.mcc;
  }
  return null;
}

export function resolveSelectedRecipient(
  selection: string,
  customName: string,
  merchants: MerchantOut[],
  selectedBusinessType: Category | '',
): ResolvedRecipient {
  if (selection.startsWith('merchant:')) {
    const merchantId = selection.slice('merchant:'.length);
    const merchant = merchants.find((m) => m.merchant_id === merchantId);
    if (merchant) {
      // Keep merchant_id only when using its stored category; if user changed/cleared
      // Business type, let MCC or unspecified routing take effect instead.
      const matchesStored = selectedBusinessType === merchant.category;
      let channel: PaymentChannel = 'VIETQR_P2P';
      let accountTypeHint: 'MERCHANT' | 'PERSONAL' = 'PERSONAL';
      if (matchesStored || selectedBusinessType !== '') {
        channel = 'MOMO_MERCHANT';
        accountTypeHint = 'MERCHANT';
      }

      let merchantId: string | null = null;
      if (matchesStored) {
        merchantId = merchant.merchant_id;
      }

      return {
        receiverId: `MOMO_${merchant.merchant_id}`,
        displayName: merchant.name,
        merchantId,
        channel,
        accountTypeHint,
      };
    }
  }

  let channel: PaymentChannel = 'VIETQR_P2P';
  let accountTypeHint: 'MERCHANT' | 'PERSONAL' = 'PERSONAL';
  if (selectedBusinessType && selectedBusinessType !== 'Personal transfer') {
    channel = 'VIETQR_MERCHANT';
    accountTypeHint = 'MERCHANT';
  }

  if (selection.startsWith('vietqr:')) {
    const receiverId = selection.slice('vietqr:'.length);
    const shop = VIETQR_DEMO_SHOPS.find((s) => s.receiver_id === receiverId);
    if (shop) {
      return {
        receiverId: shop.receiver_id,
        displayName: shop.display_name,
        merchantId: null,
        channel,
        accountTypeHint,
      };
    }
  }

  return {
    receiverId: buildCustomReceiverId(customName),
    displayName: customName.trim(),
    merchantId: null,
    channel,
    accountTypeHint,
  };
}

export function buildTransactionPayload(
  userId: string,
  amount: number,
  message: string,
  selectedBusinessType: Category | '',
  mccList: MccOut[],
  resolved: ResolvedRecipient,
): TransactionIn {
  const mccValue = findMccForCategory(selectedBusinessType, mccList);

  return {
    transaction_id: buildTransactionId(),
    timestamp: formatVnIsoTimestamp(),
    amount,
    direction: 'OUT',
    channel: resolved.channel,
    sender: { user_id: userId },
    receiver: {
      receiver_id: resolved.receiverId,
      display_name: resolved.displayName,
      merchant_id: resolved.merchantId,
      mcc: mccValue,
      account_type_hint: resolved.accountTypeHint,
    },
    context: {
      transfer_message: message.trim(),
      city: 'Ho Chi Minh',
    },
  };
}
