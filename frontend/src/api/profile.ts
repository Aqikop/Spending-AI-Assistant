import type { ProfileIn, ProfileOut, UserProfile } from '../types/domain';
import { requestJson, USE_MOCK_API } from './config';

/**
 * Demo metadata matches data/seed/demo_user.json (monthly_income: 8,000,000đ).
 * Note: Backend ProfileOut currently sends display_name and monthly_income only;
 * wallet_balance and phone_number stay as local demo defaults until an account DB is added.
 */
export const DEFAULT_USER_PROFILE: UserProfile = {
  user_id: 'USER_001',
  display_name: 'TRAN MINH TRAC',
  phone_number: '0912345678',
  wallet_balance: 2580000,
  monthly_income: 8000000,
};

let mockProfile: UserProfile = { ...DEFAULT_USER_PROFILE };

function mergeProfileOut(profileOut: ProfileOut, phoneOverride?: string): UserProfile {
  let phone = DEFAULT_USER_PROFILE.phone_number;
  if (phoneOverride && phoneOverride.trim().length > 0) {
    phone = phoneOverride.trim();
  }

  return {
    ...DEFAULT_USER_PROFILE,
    display_name: profileOut.display_name,
    monthly_income: profileOut.monthly_income,
    phone_number: phone,
  };
}

export async function getProfile(phoneOverride?: string): Promise<UserProfile> {
  if (USE_MOCK_API) {
    let phone = mockProfile.phone_number;
    if (phoneOverride && phoneOverride.trim().length > 0) {
      phone = phoneOverride.trim();
    }
    return {
      ...mockProfile,
      phone_number: phone,
    };
  }

  const profileOut = await requestJson<ProfileOut>('/profile');
  return mergeProfileOut(profileOut, phoneOverride);
}

export async function lookupMonthlyIncome(): Promise<number> {
  const profile = await getProfile();
  return profile.monthly_income;
}

export async function maintainMonthlyIncome(nextIncome: number): Promise<number> {
  if (USE_MOCK_API) {
    mockProfile = { ...mockProfile, monthly_income: nextIncome };
    return nextIncome;
  }

  const payload: ProfileIn = { monthly_income: nextIncome };
  const updated = await requestJson<ProfileOut>('/profile', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return updated.monthly_income;
}

export function resetMockProfile(): void {
  mockProfile = { ...DEFAULT_USER_PROFILE };
}
