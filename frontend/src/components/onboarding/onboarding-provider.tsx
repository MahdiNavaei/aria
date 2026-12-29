"use client";

import React, { useState, useEffect } from "react";
import { OnboardingModal } from "./onboarding-modal";
import { isFirstRun, completeOnboarding, dismissOnboarding } from "@/lib/onboarding/manager";

/**
 * Wraps the app and shows onboarding modal for first-time users.
 * Place inside Providers but outside main content.
 */
export function OnboardingProvider({ children }: { children: React.ReactNode }) {
  const [showOnboarding, setShowOnboarding] = useState(false);

  useEffect(() => {
    // Check after mount (client-side only)
    if (isFirstRun()) {
      const raf = window.requestAnimationFrame(() => setShowOnboarding(true));
      return () => window.cancelAnimationFrame(raf);
    }
    return undefined;
  }, []);

  const handleComplete = () => {
    completeOnboarding();
    setShowOnboarding(false);
  };

  const handleDismiss = () => {
    dismissOnboarding();
    setShowOnboarding(false);
  };

  return (
    <>
      {children}
      {showOnboarding && (
        <OnboardingModal onComplete={handleComplete} onDismiss={handleDismiss} />
      )}
    </>
  );
}
