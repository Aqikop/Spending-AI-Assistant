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
import { HistoryTab } from './HistoryTab';
import { HomeExtras } from './HomeExtras';
import { HomeHeaderAndServices } from './HomeHeaderAndServices';
import { MeTab } from './MeTab';
import { RecentTransactionsCard } from './RecentTransactionsCard';

interface AppTabContentProps {
  activeTab: AppTab;
  user: UserProfile;
  transactions: LabeledTransaction[];
  homeFilteredTransactions: LabeledTransaction[];
  adviceData: AdviceResponse | null;
  allVouchers: VoucherDisplay[];
  claimedVouchers: Set<string>;
  homeSearch: string;
  pendingCount: number;
  autoLabeledCount: number;
  userMemoryCount: number;
  savingId: string | null;
  loadingAdvice: boolean;
  resetting: boolean;
  onChangeTab: (tab: AppTab) => void;
  onSearchChange: (q: string) => void;
  onNotify: (msg: string) => void;
  onOpenTransfer: () => void;
  onSelectTransaction: (tx: LabeledTransaction) => void;
  onQuickLabel: (transactionId: string, category: Category) => Promise<void>;
  onRefreshAdvice: () => Promise<void>;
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
          onOpenHistory={() => props.onChangeTab('history')}
          onOpenTransfer={props.onOpenTransfer}
        />

        <div className="px-4 pt-4 space-y-4">
          <RecentTransactionsCard
            transactions={props.homeFilteredTransactions}
            pendingCount={props.pendingCount}
            onSelectTransaction={props.onSelectTransaction}
            onQuickLabel={props.onQuickLabel}
            onOpenHistory={() => props.onChangeTab('history')}
            onOpenTransfer={props.onOpenTransfer}
            savingId={props.savingId}
          />

          <HomeExtras
            onOpenFinance={() => props.onChangeTab('finance')}
            onOpenDeals={() => props.onChangeTab('deals')}
            onNotify={props.onNotify}
            recommendedVouchers={props.adviceData?.vouchers ?? []}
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
            onClick={() => props.onChangeTab('history')}
            className="px-2.5 py-1 rounded-full bg-white/15 hover:bg-white/25 text-[10.5px] font-semibold cursor-pointer"
          >
            {props.pendingCount} needs review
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
          onSelectTransaction={props.onSelectTransaction}
          onQuickLabel={props.onQuickLabel}
          savingId={props.savingId}
        />
      )}

      {activeTab === 'finance' && (
        <FinanceTab
          adviceData={props.adviceData}
          loading={props.loadingAdvice}
          onRefreshAdvice={props.onRefreshAdvice}
          onOpenDeals={() => props.onChangeTab('deals')}
          claimedVouchers={props.claimedVouchers}
          onToggleClaimVoucher={props.onToggleClaimVoucher}
        />
      )}

      {activeTab === 'me' && (
        <MeTab
          user={props.user}
          userMemoryCount={props.userMemoryCount}
          autoLabeledCount={props.autoLabeledCount}
          unclassifiedCount={props.pendingCount}
          onResetSession={props.onResetSession}
          onSignOut={props.onSignOut}
          resetting={props.resetting}
        />
      )}
    </>
  );
}
