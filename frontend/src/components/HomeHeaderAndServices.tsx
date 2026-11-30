import { useState } from 'react';
import { formatVnd } from '../constants/categories';
import { FIGMA_ICONS, MOMO_SERVICES } from '../constants/figmaIcons';

interface HomeHeaderAndServicesProps {
  walletBalance: number;
  searchQuery: string;
  onSearchChange: (value: string) => void;
  pendingCount: number;
  onNotify: (msg: string) => void;
  onOpenHistory: () => void;
  onOpenTransfer: () => void;
}

const QUICK_ACTIONS = [
  { id: 'topup', label: 'Top Up', icon: FIGMA_ICONS.actionTopup },
  { id: 'withdraw', label: 'Withdraw', icon: FIGMA_ICONS.actionWithdraw },
  { id: 'qr', label: 'Scan QR', icon: FIGMA_ICONS.actionQr },
  { id: 'transfer', label: 'Transfer', icon: FIGMA_ICONS.actionTransfer },
];

export function HomeHeaderAndServices({
  walletBalance,
  searchQuery,
  onSearchChange,
  pendingCount,
  onNotify,
  onOpenHistory,
  onOpenTransfer,
}: HomeHeaderAndServicesProps) {
  const [balanceHidden, setBalanceHidden] = useState(false);

  let balanceDisplay = formatVnd(walletBalance);
  if (balanceHidden) {
    balanceDisplay = '••••••••';
  }

  return (
    <>
      {/* Magenta Hero Header matching Figma 2:3 */}
      <div className="bg-[#ad006c] px-4 pt-2 pb-5 text-white">
        <div className="flex items-center gap-3">
          <div className="flex-1 h-[42px] rounded-full bg-white px-3.5 flex items-center gap-2.5">
            <img src={FIGMA_ICONS.search} alt="" className="max-w-none shrink-0" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder="Search services, deals"
              className="w-full text-[12px] text-[#24242c] placeholder:text-[#797984] outline-none bg-transparent"
            />
          </div>

          <button
            type="button"
            onClick={() => {
              if (pendingCount > 0) {
                onOpenHistory();
              } else {
                onNotify('All transactions are up to date.');
              }
            }}
            aria-label="Notifications"
            className="relative size-9 flex items-center justify-center cursor-pointer"
          >
            <img src={FIGMA_ICONS.notifications} alt="" className="max-w-none shrink-0" />
            {pendingCount > 0 && (
              <span className="absolute top-1 right-1 size-[7px] rounded-full bg-[#ffd465]" />
            )}
          </button>

          <button
            type="button"
            onClick={() => onNotify('Demo flow: Tap Transfer to pay, then review Recent Transactions.')}
            aria-label="Messages"
            className="size-9 flex items-center justify-center cursor-pointer"
          >
            <img src={FIGMA_ICONS.messages} alt="" className="max-w-none shrink-0" />
          </button>
        </div>

        <div className="grid grid-cols-4 gap-2 mt-5">
          {QUICK_ACTIONS.map((action) => {
            const isDemoTransfer = action.id === 'transfer';
            let actionClass = 'opacity-50 hover:opacity-75';
            if (isDemoTransfer) {
              actionClass =
                'bg-white/15 ring-1 ring-white/75 rounded-xl hover:bg-white/25';
            }

            return (
              <button
                key={action.id}
                type="button"
                onClick={() => {
                  if (isDemoTransfer) {
                    onOpenTransfer();
                  } else {
                    onNotify('Demo focus: Tap Transfer to make a payment.');
                  }
                }}
                className={`relative flex flex-col items-center justify-center gap-2 py-1.5 transition cursor-pointer ${actionClass}`}
              >
                {isDemoTransfer && (
                  <span className="absolute -top-1.5 right-1 px-1.5 py-[1px] rounded-full bg-[#ffd465] text-[#5e3800] text-[8px] font-extrabold uppercase">
                    Demo
                  </span>
                )}
                <div className="size-[32px] flex items-center justify-center">
                  <img src={action.icon} alt="" className="max-w-none shrink-0" />
                </div>
                <span className="text-[12px] font-medium text-white whitespace-nowrap">
                  {action.label}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Wallet Balance & MoMo Services */}
      <div className="px-4 pt-4 space-y-4">
        {/* Wallet Balance Card matching Figma 2:5 */}
        <div className="bg-white rounded-[16px] h-[68px] px-3 flex items-center justify-between shadow-[0_1px_6px_rgba(20,20,30,0.03)]">
          <div className="flex items-center gap-3 min-w-0">
            <div className="size-[38px] rounded-[12px] bg-[#fdecf6] flex items-center justify-center shrink-0">
              <img src={FIGMA_ICONS.wallet} alt="" className="max-w-none shrink-0" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="text-[11px] text-[#72727e]">Wallet balance</span>
                <button
                  type="button"
                  onClick={() => setBalanceHidden((prev) => !prev)}
                  aria-label="Toggle balance visibility"
                  className="p-0.5 hover:opacity-75 cursor-pointer"
                >
                  <img src={FIGMA_ICONS.eye} alt="" className="max-w-none shrink-0" />
                </button>
              </div>
              <p className="text-[18.5px] font-bold text-[#24242c] tracking-tight leading-tight mt-0.5">
                {balanceDisplay}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onNotify('Linked bank: Vietcombank •••• 6789')}
            className="pl-3.5 border-l border-[#eeeef2] flex items-center gap-2 shrink-0 cursor-pointer hover:opacity-80"
          >
            <div className="size-[24px] rounded-[8px] bg-[#fdecf6] flex items-center justify-center">
              <img src={FIGMA_ICONS.bank} alt="" className="max-w-none shrink-0" />
            </div>
            <div className="text-left leading-tight">
              <p className="text-[11px] text-[#72727e]">Link</p>
              <p className="text-[12px] font-semibold text-[#30303b]">bank</p>
            </div>
            <img src={FIGMA_ICONS.chevronRight} alt="" className="max-w-none shrink-0 ml-1" />
          </button>
        </div>

        {/* MoMo Services 4x3 Grid */}
        <div className="bg-white rounded-[16px] p-3.5 shadow-[0_1px_6px_rgba(20,20,30,0.03)]">
          <div className="flex items-center justify-between gap-2 mb-3.5">
            <h2 className="text-[15px] font-bold text-[#272732]">MoMo Services</h2>
            <span className="px-2 py-0.5 rounded-full bg-[#fdecf6] text-[#ad006c] text-[9.5px] font-semibold">
              Demo: Tap Transfer ↓
            </span>
          </div>

          <div className="grid grid-cols-4 gap-y-3.5 gap-x-1">
            {MOMO_SERVICES.map((svc) => {
              const isDemoTransfer = svc.id === 'transfer';
              let itemOpacityClass = 'opacity-45 hover:opacity-70';
              let labelClass = 'text-[#5b5b68] font-medium';
              if (isDemoTransfer) {
                itemOpacityClass = 'ring-1 ring-[#eab4d3] bg-[#fff7fb] rounded-xl py-1';
                labelClass = 'text-[#ad006c] font-bold';
              }

              return (
                <button
                  key={svc.id}
                  type="button"
                  onClick={() => {
                    if (isDemoTransfer) {
                      onOpenTransfer();
                    } else {
                      onNotify('Not in demo scope — please tap Transfer.');
                    }
                  }}
                  className={`relative flex flex-col items-center text-center group cursor-pointer transition ${itemOpacityClass}`}
                >
                  <div
                    className={`size-[32px] rounded-[10px] ${svc.tileBg} flex items-center justify-center group-hover:scale-105 transition`}
                  >
                    <img src={svc.icon} alt="" className="max-w-none shrink-0" />
                  </div>
                  <span className={`mt-1.5 text-[10.5px] leading-[1.2] px-0.5 ${labelClass}`}>
                    {svc.label}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </>
  );
}
