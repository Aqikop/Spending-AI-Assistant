import { SEED_MCC_CODES, SEED_MERCHANTS } from '../constants/catalog';
import type { MccOut, MerchantOut } from '../types/domain';
import { requestJson, USE_MOCK_API } from './config';

/**
 * Load all registered MoMo merchants from GET /merchants (or seeded offline catalog).
 */
export async function listMerchants(): Promise<MerchantOut[]> {
  if (USE_MOCK_API) {
    return [...SEED_MERCHANTS];
  }
  return requestJson<MerchantOut[]>('/merchants');
}

/**
 * Load all supported MCC business types from GET /mcc (or seeded offline catalog).
 */
export async function listMccCodes(): Promise<MccOut[]> {
  if (USE_MOCK_API) {
    return [...SEED_MCC_CODES];
  }
  return requestJson<MccOut[]>('/mcc');
}
