import { useCallback, useEffect, useMemo, useState } from 'react';
import { loginUser, logoutUser } from './api/auth';
import {
  getSavedUserMemoryCount,
  getSpendingAdvice,
  listTransactions,
  listVouchers,
  resetDemoSession,
  submitTransaction,
  submitUserLabel,
} from './api/spending';
import { AppTabContent } from './components/AppTabContent';
import type { HistoryFilterKey } from './components/HistoryTab';
import { HomePageLayout } from './components/HomePageLayout';
import { LoginScreen } from './components/LoginScreen';
import { TransactionDetailSheet } from './components/TransactionDetailSheet';
import { TransactionPage } from './components/TransactionPage';
import type {
  AdviceResponse,
  AppTab,
  AuthSession,
  Category,
  LabeledTransaction,
  TransactionIn,
  VoucherDisplay,
} from './types/domain';

export function App() {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [activeTab, setActiveTab] = useState<AppTab>('home');
  const [transactions, setTransactions] = useState<LabeledTransaction[]>([]);
  const [adviceData, setAdviceData] = useState<AdviceResponse | null>(null);
  const [adviceMonth, setAdviceMonth] = useState<string | null>(null);
  const [allVouchers, setAllVouchers] = useState<VoucherDisplay[]>([]);
  const [selectedTx, setSelectedTx] = useState<LabeledTransaction | null>(null);
  const [showTransferPage, setShowTransferPage] = useState(false);
  const [homeSearch, setHomeSearch] = useState('');
  const [historyFilter, setHistoryFilter] = useState<HistoryFilterKey>('ALL');
  const [historyMonth, setHistoryMonth] = useState<string>('');
  const [historySearch, setHistorySearch] = useState('');
  const [savingId, setSavingId] = useState<string | null>(null);
  const [loadingAdvice, setLoadingAdvice] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [claimedVouchers, setClaimedVouchers] = useState<Set<string>>(() => new Set());
  const [toast, setToast] = useState<string | null>(null);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 2600);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const loadWorkspaceData = useCallback(async () => {
    const [txs, vouchers] = await Promise.all([
      listTransactions(),
      listVouchers(),
    ]);
    setTransactions(txs);
    setAllVouchers(vouchers);
    setAdviceData(null);
    setAdviceMonth(null);
  }, []);

  async function handleLogin(phone: string, password: string) {
    const auth = await loginUser(phone, password);
    setSession(auth);
    setActiveTab('home');
    setHistoryFilter('ALL');
    setHistoryMonth('');
    setHistorySearch('');
    setShowTransferPage(false);
    await loadWorkspaceData();
  }

  async function handleSignOut() {
    await logoutUser();
    setSession(null);
    setAdviceData(null);
    setAdviceMonth(null);
    setSelectedTx(null);
    setShowTransferPage(false);
  }

  async function handleSelectCategory(
    transactionId: string,
    category: Category,
  ): Promise<LabeledTransaction | null> {
    if (!session) return null;
    setSavingId(transactionId);
    try {
      const updated = await submitUserLabel(transactionId, category);
      setTransactions(updated);
      const refreshedItem =
        updated.find((t) => t.transaction.transaction_id === transactionId) ?? null;
      setSelectedTx((prev) => {
        if (prev && prev.transaction.transaction_id === transactionId) {
          return refreshedItem;
        }
        return prev;
      });
      showToast(`Saved as "${category}" · Remembered for future payments`);
      return refreshedItem;
    } finally {
      setSavingId(null);
    }
  }

  async function handleCreateTransaction(txn: TransactionIn): Promise<LabeledTransaction> {
    const created = await submitTransaction(txn);
    const updatedList = await listTransactions();
    setTransactions(updatedList);
    setSession((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        user: {
          ...prev.user,
          wallet_balance: Math.max(0, prev.user.wallet_balance - txn.amount),
        },
      };
    });
    return created;
  }

  async function handleRefreshAdvice(month?: string) {
    if (!session) return;
    setLoadingAdvice(true);
    try {
      const nextAdvice = await getSpendingAdvice(true, month);
      setAdviceData(nextAdvice);
      setAdviceMonth(month ?? null);
      showToast('AI spending advice updated');
    } finally {
      setLoadingAdvice(false);
    }
  }

  async function handleResetSession() {
    if (!session) return;
    setResetting(true);
    try {
      const resetTxs = await resetDemoSession();
      setTransactions(resetTxs);
      setSelectedTx(null);
      setShowTransferPage(false);
      setClaimedVouchers(new Set());
      const freshAuth = await loginUser(session.user.phone_number, '');
      setSession(freshAuth);
      setAdviceData(null);
      setAdviceMonth(null);
      showToast('Demo session reset to initial data');
    } finally {
      setResetting(false);
    }
  }

  function handleToggleClaimVoucher(voucherId: string) {
    setClaimedVouchers((prev) => {
      const next = new Set(prev);
      if (next.has(voucherId)) {
        next.delete(voucherId);
        showToast('Removed from saved vouchers');
      } else {
        next.add(voucherId);
        showToast('Voucher saved to your wallet');
      }
      return next;
    });
  }

  const pendingCount = useMemo(
    () =>
      transactions.filter(
        (t) => t.state === 'UNCLASSIFIED' || Boolean(t.is_suggested),
      ).length,
    [transactions],
  );

  function handleOpenNeedsReview() {
    setHistoryFilter('NEEDS_REVIEW');
    setHistoryMonth('ALL');
    setHistorySearch('');
    setActiveTab('history');
  }

  const autoLabeledCount = useMemo(
    () => transactions.filter((t) => t.state === 'AUTO_LABELED').length,
    [transactions],
  );

  const homeFilteredTransactions = useMemo(() => {
    const q = homeSearch.trim().toLowerCase();
    if (!q) return transactions;
    return transactions.filter(
      (item) =>
        item.transaction.receiver.display_name.toLowerCase().includes(q) ||
        (item.category ?? 'unclassified').toLowerCase().includes(q),
    );
  }, [transactions, homeSearch]);

  if (!session) {
    return <LoginScreen onLogin={handleLogin} />;
  }

  function renderOverlay() {
    if (showTransferPage && session) {
      return (
        <TransactionPage
          userId={session.user.user_id}
          walletBalance={session.user.wallet_balance}
          onSubmitTransaction={handleCreateTransaction}
          onQuickSelectCategory={handleSelectCategory}
          onClose={() => setShowTransferPage(false)}
        />
      );
    }
    return (
      <TransactionDetailSheet
        item={selectedTx}
        onClose={() => setSelectedTx(null)}
        onSelectCategory={async (transactionId, category) => {
          await handleSelectCategory(transactionId, category);
        }}
        saving={savingId !== null}
      />
    );
  }

  return (
    <HomePageLayout
      activeTab={activeTab}
      onChangeTab={setActiveTab}
      pendingCount={pendingCount}
      toast={toast}
      overlay={renderOverlay()}
    >
      <AppTabContent
        activeTab={activeTab}
        user={session.user}
        transactions={transactions}
        homeFilteredTransactions={homeFilteredTransactions}
        adviceData={adviceData}
        adviceMonth={adviceMonth}
        allVouchers={allVouchers}
        claimedVouchers={claimedVouchers}
        homeSearch={homeSearch}
        historyFilter={historyFilter}
        historyMonth={historyMonth}
        historySearch={historySearch}
        pendingCount={pendingCount}
        autoLabeledCount={autoLabeledCount}
        userMemoryCount={getSavedUserMemoryCount()}
        savingId={savingId}
        loadingAdvice={loadingAdvice}
        resetting={resetting}
        onChangeTab={setActiveTab}
        onHistoryFilterChange={setHistoryFilter}
        onHistoryMonthChange={setHistoryMonth}
        onHistorySearchChange={setHistorySearch}
        onOpenNeedsReview={handleOpenNeedsReview}
        onSearchChange={setHomeSearch}
        onNotify={showToast}
        onOpenTransfer={() => setShowTransferPage(true)}
        onSelectTransaction={setSelectedTx}
        onQuickLabel={async (transactionId, category) => {
          await handleSelectCategory(transactionId, category);
        }}
        onRefreshAdvice={handleRefreshAdvice}
        onToggleClaimVoucher={handleToggleClaimVoucher}
        onResetSession={handleResetSession}
        onSignOut={handleSignOut}
      />
    </HomePageLayout>
  );
}
export default App;
