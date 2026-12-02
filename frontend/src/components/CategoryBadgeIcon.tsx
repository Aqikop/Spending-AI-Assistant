import { CATEGORY_ICONS } from '../constants/figmaIcons';
import type { Category } from '../types/domain';

interface CategoryBadgeIconProps {
  category: Category;
  size?: 'sm' | 'md';
  dotColor?: string;
}

export function CategoryBadgeIcon({
  category,
  size = 'sm',
  dotColor,
}: CategoryBadgeIconProps) {
  const icon = CATEGORY_ICONS[category];
  const boxSize = size === 'md' ? 'size-7 rounded-lg' : 'size-5 rounded-md';
  const imgSize = size === 'md' ? 'size-4' : 'size-3.5';

  return (
    <span
      className={`relative ${boxSize} ${icon.tileBg} flex items-center justify-center shrink-0`}
    >
      <img src={icon.src} alt="" className={`${imgSize} object-contain`} />
      {dotColor && (
        <span
          className="absolute -bottom-0.5 -right-0.5 size-2 rounded-full ring-1 ring-white"
          style={{ backgroundColor: dotColor }}
        />
      )}
    </span>
  );
}
