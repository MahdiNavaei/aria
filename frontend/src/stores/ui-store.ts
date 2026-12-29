import { create } from "zustand";

interface UIState {
  sidebarCollapsed: boolean;
  mobileNavOpen: boolean;
  statusLineEnabled: boolean;
  locale: "en" | "fa";
  voiceInputEnabled: boolean;
  shortcutsHelpOpen: boolean;
  toggleSidebar: () => void;
  setMobileNavOpen: (open: boolean) => void;
  setStatusLineEnabled: (enabled: boolean) => void;
  setLocale: (l: "en" | "fa") => void;
  toggleVoiceInput: () => void;
  setShortcutsHelpOpen: (open: boolean) => void;
}

export const useUIStore = create<UIState>((set) => ({
  sidebarCollapsed: false,
  mobileNavOpen: false,
  statusLineEnabled: true,
  locale: "en",
  voiceInputEnabled: false,
  shortcutsHelpOpen: false,
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  setMobileNavOpen: (mobileNavOpen) => set({ mobileNavOpen }),
  setStatusLineEnabled: (statusLineEnabled) => set({ statusLineEnabled }),
  setLocale: (locale) => set({ locale }),
  toggleVoiceInput: () => set((s) => ({ voiceInputEnabled: !s.voiceInputEnabled })),
  setShortcutsHelpOpen: (shortcutsHelpOpen) => set({ shortcutsHelpOpen }),
}));
