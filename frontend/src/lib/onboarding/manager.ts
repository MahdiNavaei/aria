/**
 * Onboarding Manager — First-run detection and state persistence.
 * Stores onboarding state in localStorage.
 */

const STORAGE_KEY = "aria_onboarding";

export interface OnboardingState {
  completed: boolean;
  completedSteps: string[];
  dismissedAt?: string;
  startedAt: string;
}

function getDefaultState(): OnboardingState {
  return {
    completed: false,
    completedSteps: [],
    startedAt: new Date().toISOString(),
  };
}

export function getOnboardingState(): OnboardingState {
  if (typeof window === "undefined") return getDefaultState();

  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw);
  } catch {
    // Corrupted state, reset
  }
  return getDefaultState();
}

export function saveOnboardingState(state: OnboardingState): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

export function isFirstRun(): boolean {
  if (typeof window === "undefined") return false;
  const state = getOnboardingState();
  return !state.completed && !state.dismissedAt;
}

export function completeOnboarding(): void {
  const state = getOnboardingState();
  state.completed = true;
  saveOnboardingState(state);
}

export function dismissOnboarding(): void {
  const state = getOnboardingState();
  state.dismissedAt = new Date().toISOString();
  saveOnboardingState(state);
}

export function resetOnboarding(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(STORAGE_KEY);
}
