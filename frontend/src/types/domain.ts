export type Category =
  | 'Food & Drink'
  | 'Groceries & Market'
  | 'Transport'
  | 'Shopping'
  | 'Entertainment & Outdoor'
  | 'Bills & Utilities'
  | 'Housing & Rent'
  | 'Health & Education'
  | 'Personal transfer'
  | 'Other';

export type LabelState = 'AUTO_LABELED' | 'UNCLASSIFIED' | 'USER_LABELED';

export type ConfidenceLevel = 'high' | 'medium' | 'low';

export type DecisionSource = 'lookup' | 'memory' | 'AI' | 'user';

export type PaymentChannel =
  | 'MOMO_MERCHANT'
  | 'VIETQR_MERCHANT'
  | 'VIETQR_P2P'
  | 'P2P_TRANSFER';

export type AIStatus = 'OK' | 'PENDING_AI_UNAVAILABLE' | 'AI_REQUIRED';

export type VoucherTheme = 'blue' | 'purple' | 'pink' | 'amber';

export interface Decision {
  transaction_id: string;
  category: Category | null;
  confidence: ConfidenceLevel;
  action: 'AUTO_LABELED' | 'SUGGESTED' | 'UNCLASSIFIED';
  suggested_buttons: Category[];
}

export interface TransactionIn {
  transaction_id: string;
  timestamp: string;
  amount: number;
  direction?: 'OUT' | 'IN';
  channel: PaymentChannel;
  sender: {
    user_id: string;
  };
  receiver: {
    receiver_id: string;
    display_name: string;
    merchant_id: string | null;
    mcc: string | null;
    account_type_hint: 'MERCHANT' | 'PERSONAL';
  };
  context: {
    transfer_message: string;
    city?: string;
  };
}

export interface LabeledTransaction {
  transaction: TransactionIn;
  state: LabelState;
  category: Category | null;
  is_suggested?: boolean;
  source: DecisionSource;
  ai_status?: AIStatus;
  decision: Decision | null;
}

export interface TransactionDetailOut {
  labeled: LabeledTransaction;
}

export interface PendingItemOut {
  labeled: LabeledTransaction;
  suggested_buttons: Category[];
  receiver_sender_count: number;
}

export interface CategoryTotalOut {
  category: Category;
  total: number;
  count: number;
}

export interface MerchantOut {
  merchant_id: string;
  name: string;
  category: Category;
}

export interface MccOut {
  mcc: string;
  description: string;
  category: Category;
}

export interface VoucherOut {
  voucher_id: string;
  title: string;
  category: Category;
  why?: string;
}

export interface VoucherDisplay extends VoucherOut {
  why: string;
  tag: string;
  headline: string;
  subline: string;
  subtitle: string;
  cta_label: string;
  theme: VoucherTheme;
}

export interface CategoryRow {
  category: Category;
  total: number;
  share_of_income: number;
  change_vs_last_month: number | null;
  cuttable: boolean;
}

export interface AdviceOut {
  status: 'ok' | 'not_enough_data';
  table: CategoryRow[];
  cut_categories: Category[];
  advice: string | null;
  management_tips: string[];
  vouchers: VoucherOut[];
}

export interface ErrorOut {
  code: 'AI_UNAVAILABLE' | 'AI_REQUIRED';
  message: string;
}

export interface CategorySummaryRow extends CategoryRow {
  count: number;
  share_of_spending: number;
  unclassified_count?: number;
}

export interface AdviceResponse {
  status: 'ok' | 'not_enough_data' | 'ai_unavailable';
  message?: string;
  monthly_income: number;
  total_spent: number;
  unclassified_count: number;
  unclassified_share: number;
  table: CategorySummaryRow[];
  cut_categories: Category[];
  advice: string | null;
  management_tips: string[];
  vouchers: VoucherDisplay[];
}

export interface ProfileIn {
  monthly_income: number;
}

export interface ProfileOut {
  display_name: string;
  monthly_income: number;
}

export interface UserProfile extends ProfileOut {
  user_id: string;
  phone_number: string;
  wallet_balance: number;
}

export interface AuthSession {
  session_id: string;
  user: UserProfile;
  authenticated_at: string;
}

export type AppTab = 'home' | 'deals' | 'history' | 'finance' | 'me';
