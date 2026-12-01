import { Landmark, Plus, Search, X } from 'lucide-react';
import { useMemo, useState } from 'react';
import { VIETQR_DEMO_SHOPS } from '../constants/catalog';
import type { MerchantOut } from '../types/domain';

interface RecipientPickerSheetProps {
  open: boolean;
  merchants: MerchantOut[];
  selectedValue: string;
  onSelect: (value: string, customName?: string) => void;
  onClose: () => void;
}

export function RecipientPickerSheet({
  open,
  merchants,
  selectedValue,
  onSelect,
  onClose,
}: RecipientPickerSheetProps) {
  const [query, setQuery] = useState('');

  const trimmedQuery = query.trim();
  const normalizedQuery = trimmedQuery.toLowerCase();

  const filteredQrShops = useMemo(() => {
    if (!normalizedQuery) {
      return VIETQR_DEMO_SHOPS;
    }
    return VIETQR_DEMO_SHOPS.filter((shop) =>
      shop.display_name.toLowerCase().includes(normalizedQuery),
    );
  }, [normalizedQuery]);

  const filteredMerchants = useMemo(() => {
    if (!normalizedQuery) {
      return merchants;
    }
    return merchants.filter((m) => m.name.toLowerCase().includes(normalizedQuery));
  }, [merchants, normalizedQuery]);

  if (!open) {
    return null;
  }

  function handlePick(value: string, customName?: string) {
    onSelect(value, customName);
    setQuery('');
    onClose();
  }

  function getRowStyle(value: string): string {
    if (selectedValue === value) {
      return 'bg-[#fff3f8]';
    }
    return 'hover:bg-[#f7f8fa]';
  }

  return (
    <div className="absolute inset-0 z-40 flex flex-col justify-end bg-black/45 backdrop-blur-[1px]">
      <div className="bg-white rounded-t-[24px] h-[84%] flex flex-col shadow-2xl animate-[fadeIn_0.15s_ease-out]">
        {/* Header matching modal sheet */}
        <div className="px-4 pt-4 pb-3 border-b border-[#f0f0f5] flex items-center justify-between">
          <div className="w-6" />
          <h2 className="text-[15px] font-bold text-[#24242c]">Select Recipient</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close recipient picker"
            className="size-7 rounded-full bg-[#f5f6f8] hover:bg-[#eceef2] flex items-center justify-center text-[#595966] cursor-pointer"
          >
            <X className="size-4" />
          </button>
        </div>

        {/* Search bar */}
        <div className="px-4 pt-3 pb-2">
          <div className="h-10 rounded-full border border-[#e3e4ea] bg-[#f8f9fb] px-3.5 flex items-center gap-2 focus-within:border-[#ad006c] focus-within:bg-white transition">
            <Search className="size-4 text-[#7b7b87] shrink-0" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search or type recipient name"
              className="w-full text-[12.5px] text-[#24242c] placeholder:text-[#8d8d99] outline-none bg-transparent"
            />
          </div>
        </div>

        {/* Recipient List */}
        <div className="flex-1 overflow-y-auto momo-scroll px-4 pb-5 space-y-4">
          {trimmedQuery.length > 0 && (
            <button
              type="button"
              onClick={() => handlePick('__custom__', trimmedQuery)}
              className="w-full flex items-center gap-3 p-2.5 rounded-xl bg-[#fff5fa] border border-[#f5cbe0] hover:bg-[#fdeaf4] text-left transition cursor-pointer"
            >
              <div className="size-9 rounded-full bg-[#fdecf6] text-[#ad006c] flex items-center justify-center shrink-0">
                <Plus className="size-4" />
              </div>
              <div className="min-w-0">
                <p className="text-[12.5px] font-bold text-[#8d0057] truncate">
                  Use &ldquo;{trimmedQuery}&rdquo;
                </p>
                <p className="text-[10.5px] text-[#8d5274]">Send to new recipient</p>
              </div>
            </button>
          )}

          {filteredQrShops.length > 0 && (
            <div className="space-y-1">
              <p className="text-[11.5px] font-bold text-[#7b7b87] px-1 pt-1">
                Recent Transfers
              </p>
              <div className="divide-y divide-[#f2f2f7]">
                {filteredQrShops.map((shop) => {
                  const value = `vietqr:${shop.receiver_id}`;
                  return (
                    <button
                      key={shop.receiver_id}
                      type="button"
                      onClick={() => handlePick(value)}
                      className={`w-full flex items-center gap-3 px-2 py-2.5 rounded-xl text-left transition cursor-pointer ${getRowStyle(value)}`}
                    >
                      <div className="size-9 rounded-full bg-[#f0f4ff] text-[#4563a8] flex items-center justify-center shrink-0">
                        <Landmark className="size-4" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-[13px] font-semibold text-[#24242c] truncate">
                          {shop.display_name}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {filteredMerchants.length > 0 && (
            <div className="space-y-1">
              <p className="text-[11.5px] font-bold text-[#7b7b87] px-1 pt-1">
                Saved Businesses
              </p>
              <div className="divide-y divide-[#f2f2f7]">
                {filteredMerchants.map((merchant) => {
                  const value = `merchant:${merchant.merchant_id}`;
                  return (
                    <button
                      key={merchant.merchant_id}
                      type="button"
                      onClick={() => handlePick(value)}
                      className={`w-full flex items-center gap-3 px-2 py-2.5 rounded-xl text-left transition cursor-pointer ${getRowStyle(value)}`}
                    >
                      <div className="size-9 rounded-full bg-[#fdecf6] text-[#ad006c] flex items-center justify-center shrink-0">
                        <Landmark className="size-4" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-[13px] font-semibold text-[#24242c] truncate">
                          {merchant.name}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {filteredQrShops.length === 0 && filteredMerchants.length === 0 && !trimmedQuery && (
            <p className="py-8 text-center text-[12px] text-[#8a8a96]">
              No recipients found.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
