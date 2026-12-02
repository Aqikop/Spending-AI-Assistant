import type {
  AdviceResponse,
  AppTab,
  Category,
  LabeledTransaction,
  UserProfile,
  VoucherDisplay,
} from '../types/domain';
import { DealsTab } from './DealsTab';
import { FinanceTab } from './FinanceTab';
import { HistoryTab, type HistoryFilterKey } from './HistoryTab';
import { HomeHeaderAndServices } from './HomeHeaderAndServices';
import { MeTab } from './MeTab';
import { RecentTransactionsCard } from './RecentTransactionsCard';

interface AppTabContentProps {
  activeTab: AppTab;
  user: UserProfile;
  transactions: LabeledTransaction[];
  homeFilteredTransactions: LabeledTransaction[];
  adviceData: AdviceResponse | null;
  adviceMonth: string | null;
  allVouchers: VoucherDisplay[];
  claimedVouchers: Set<string>;
  homeSearch: string;
  historyFilter: HistoryFilterKey;
  historyMonth: string;
  historySearch: string;
  pendingCount: number;
  autoLabeledCount: number;
  userMemoryCount: number;
  savingId: string | null;
  loadingAdvice: boolean;
  resetting: boolean;
  onChangeTab: (tab: AppTab) => void;
  onHistoryFilterChange: (filter: HistoryFilterKey) => void;
  onHistoryMonthChange: (month: string) => void;
  onHistorySearchChange: (q: string) => void;
  onOpenNeedsReview: () => void;
  onSearchChange: (q: string) => void;
  onNotify: (msg: string) => void;
  onOpenTransfer: () => void;
  onSelectTransaction: (tx: LabeledTransaction) => void;
  onQuickLabel: (transactionId: string, category: Category) => Promise<void>;
  onRefreshAdvice: (month?: string) => Promise<void>;
  onToggleClaimVoucher: (voucherId: string) => void;
  onResetSession: () => Promise<void>;
  onSignOut: () => Promise<void>;
}

const TAB_TITLES: Record<AppTab, string> = {
  home: 'Home',
  deals: 'Deals & Vouchers',
  history: 'Transaction History',
  finance: 'Manage Spending',
  me: 'My MoMo',
};

export function AppTabContent(props: AppTabContentProps) {
  const { activeTab } = props;

  if (activeTab === 'home') {
    return (
      <>
        <HomeHeaderAndServices
          walletBalance={props.user.wallet_balance}
          searchQuery={props.homeSearch}
          onSearchChange={props.onSearchChange}
          pendingCount={props.pendingCount}
          onNotify={props.onNotify}
          onOpenHistory={props.onOpenNeedsReview}
          onOpenTransfer={props.onOpenTransfer}
        />

        <div className="px-4 pt-4 pb-6">
          <RecentTransactionsCard
            transactions={props.homeFilteredTransactions}
            pendingCount={props.pendingCount}
            onSelectTransaction={props.onSelectTransaction}
            onQuickLabel={props.onQuickLabel}
            onOpenNeedsReview={props.onOpenNeedsReview}
            savingId={props.savingId}
          />
        </div>
      </>
    );
  }

  return (
    <>
      <div className="bg-[#ad006c] px-4 py-3 text-white flex items-center justify-between">
        <h1 className="text-[17px] font-bold tracking-tight">{TAB_TITLES[activeTab]}</h1>
        {props.pendingCount > 0 && activeTab !== 'history' && (
          <button
            type="button"
            onClick={props.onOpenNeedsReview}
            className="px-2.5 py-1 rounded-full bg-white/15 hover:bg-white/25 text-[10.5px] font-semibold cursor-pointer"
          >
            {props.pendingCount} to classify
          </button>
        )}
      </div>

      {activeTab === 'deals' && (
        <DealsTab
          recommendedVouchers={props.adviceData?.vouchers ?? []}
          allVouchers={props.allVouchers}
          claimedVouchers={props.claimedVouchers}
          onToggleClaim={props.onToggleClaimVoucher}
        />
      )}

      {activeTab === 'history' && (
        <HistoryTab
          transactions={props.transactions}
          filter={props.historyFilter}
          onFilterChange={props.onHistoryFilterChange}
          selectedMonth={props.historyMonth}
          onMonthChange={props.onHistoryMonthChange}
          searchQuery={props.historySearch}
          onSearchChange={props.onHistorySearchChange}
          onSelectTransaction={props.onSelectTransaction}
          onQuickLabel={props.onQuickLabel}
          savingId={props.savingId}
        />
      )}

      {activeTab === 'finance' && (
        <FinanceTab
          adviceData={props.adviceData}
          adviceMonth={props.adviceMonth}
          transactions={props.transactions}
          monthlyIncome={props.user.monthly_income}
          claimedVouchers={props.claimedVouchers}
          loading={props.loadingAdvice}
          savingId={props.savingId}
          onRefreshAdvice={props.onRefreshAdvice}
          onOpenDeals={() => props.onChangeTab('deals')}
          onToggleClaimVoucher={props.onToggleClaimVoucher}
          onSelectTransaction={props.onSelectTransaction}
          onQuickLabel={props.onQuickLabel}
        />
      )}

      {activeTab === 'me' && (
        <MeTab
          user={props.user}
          userMemoryCount={props.userMemoryCount}
          autoLabeledCount={props.autoLabeledCount}
          unclassifiedCount={props.pendingCount}
          onResetSession={props.onResetSession}
          resetting={props.resetting}
          onSignOut={props.onSignOut}
        />
      )}
    </>
  );
}
