import { create } from "zustand";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: string;
}

interface ChatState {
  messages: ChatMessage[];
  isProcessing: boolean;
  addMessage: (m: ChatMessage) => void;
  setProcessing: (p: boolean) => void;
  clear: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  isProcessing: false,
  addMessage: (m) => set((s) => ({ messages: [...s.messages, m] })),
  setProcessing: (isProcessing) => set({ isProcessing }),
  clear: () => set({ messages: [], isProcessing: false }),
}));
