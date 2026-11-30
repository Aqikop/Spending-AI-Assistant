import { MinusCircle, Search, X } from 'lucide-react';
import { useMemo, useState } from 'react';
import { ALLOWED_CATEGORIES } from '../constants/categories';
import { CATEGORY_ICONS } from '../constants/figmaIcons';
import type { Category } from '../types/domain';

interface BusinessTypePickerSheetProps {
  open: boolean;
  selectedCategory: Category | '';
  onSelect: (category: Category | '') => void;
  onClose: () => void;
}

export function BusinessTypePickerSheet({
  open,
  selectedCategory,
  onSelect,
  onClose,
}: BusinessTypePickerSheetProps) {
  const [query, setQuery] = useState('');

  const normalizedQuery = query.trim().toLowerCase();
  const filteredCategories = useMemo(() => {
    if (!normalizedQuery) {
      return ALLOWED_CATEGORIES;
    }
    return ALLOWED_CATEGORIES.filter((cat) => cat.toLowerCase().includes(normalizedQuery));
  }, [normalizedQuery]);

  if (!open) {
    return null;
  }

  function handlePick(category: Category | '') {
    onSelect(category);
    setQuery('');
    onClose();
  }

  function getRowStyle(value: Category | ''): string {
    if (selectedCategory === value) {
      return 'bg-[#fff3f8]';
    }
    return 'hover:bg-[#f7f8fa]';
  }

  return (
    <div className="absolute inset-0 z-40 flex flex-col justify-end bg-black/45 backdrop-blur-[1px]">
      <div className="bg-white rounded-t-[24px] h-[84%] flex flex-col shadow-2xl animate-[fadeIn_0.15s_ease-out]">
        {/* Header */}
        <div className="px-4 pt-4 pb-3 border-b border-[#f0f0f5] flex items-center justify-between">
          <div className="w-6" />
          <h2 className="text-[15px] font-bold text-[#24242c]">Select Business Type</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close business type picker"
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
              placeholder="Search business type"
              className="w-full text-[12.5px] text-[#24242c] placeholder:text-[#8d8d99] outline-none bg-transparent"
            />
          </div>
        </div>

        {/* 10 Categories + Blank */}
        <div className="flex-1 overflow-y-auto momo-scroll px-4 pb-5 divide-y divide-[#f2f2f7]">
          <button
            type="button"
            onClick={() => handlePick('')}
            className={`w-full flex items-center gap-3 px-2 py-3 rounded-xl text-left transition cursor-pointer ${getRowStyle('')}`}
          >
            <div className="size-9 rounded-[12px] bg-[#f2f3f7] text-[#6d6d7a] flex items-center justify-center shrink-0">
              <MinusCircle className="size-4" />
            </div>
            <p className="text-[13px] font-semibold text-[#24242c]">Unspecified (Leave blank)</p>
          </button>

          {filteredCategories.map((cat) => {
            const icon = CATEGORY_ICONS[cat];
            return (
              <button
                key={cat}
                type="button"
                onClick={() => handlePick(cat)}
                className={`w-full flex items-center gap-3 px-2 py-3 rounded-xl text-left transition cursor-pointer ${getRowStyle(cat)}`}
              >
                <div
                  className={`size-9 rounded-[12px] ${icon.tileBg} flex items-center justify-center shrink-0`}
                >
                  <img src={icon.src} alt="" className="max-w-none shrink-0" />
                </div>
                <p className="text-[13px] font-semibold text-[#24242c] truncate">{cat}</p>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
