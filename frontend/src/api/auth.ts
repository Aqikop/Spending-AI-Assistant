import type { AuthSession } from '../types/domain';
import { USE_MOCK_API } from './config';
import { getProfile } from './profile';

let activeSession: AuthSession | null = null;

/**
 * Sign in to MoMo.
 *
 * When USE_MOCK_API is true, logs directly into the demo profile.
 * When connected to the current cookie-session backend, bootstraps the session
 * via GET /profile (see docs/auth_and_profile_proposal.md for full login/DB proposal).
 */
export async function loginUser(
  phoneNumber: string,
  password: string,
): Promise<AuthSession> {
  void password;

  const user = await getProfile(phoneNumber);
  const sessionId = USE_MOCK_API ? 'demo-session-user-001' : 'cookie-session';

  activeSession = {
    session_id: sessionId,
    user,
    authenticated_at: new Date().toISOString(),
  };
  return activeSession;
}

export async function logoutUser(): Promise<void> {
  activeSession = null;
}

export function getActiveSession(): AuthSession | null {
  return activeSession;
}
