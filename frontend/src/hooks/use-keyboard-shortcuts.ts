"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAgentStore } from "@/stores/agent-store";
import { useUIStore } from "@/stores/ui-store";
import { useLocalAuth } from "@/components/auth/api-auth-gate";

interface ShortcutMap {
  [key: string]: () => void;
}

export function useKeyboardShortcuts() {
  const router = useRouter();
  const isAdmin = useLocalAuth()?.isAdmin === true;

  useEffect(() => {
    const shortcuts: ShortcutMap = {
      "1": () => router.push("/"),
      "2": () => router.push("/tasks"),
      "3": () => router.push("/hitl"),
      "4": () => router.push("/jobs"),
      ...(isAdmin ? {
        "5": () => router.push("/analytics"),
        "6": () => router.push("/artifacts"),
        "7": () => router.push("/inspector"),
      } : {}),
      "8": () => router.push("/settings"),
    };

    function handleKeyDown(e: KeyboardEvent) {
      const isMeta = e.ctrlKey || e.metaKey;
      const keyLower = e.key.toLowerCase();

      // Ctrl+H - show/hide shortcut help
      if (isMeta && keyLower === "h") {
        e.preventDefault();
        const { shortcutsHelpOpen, setShortcutsHelpOpen } = useUIStore.getState();
        setShortcutsHelpOpen(!shortcutsHelpOpen);
        return;
      }

      // Ctrl+Shift+V - toggle voice input
      if (isMeta && e.shiftKey && keyLower === "v") {
        e.preventDefault();
        useUIStore.getState().toggleVoiceInput();
        return;
      }

      // F11 - fullscreen toggle
      if (e.key === "F11") {
        e.preventDefault();
        if (!document.fullscreenElement) {
          void document.documentElement.requestFullscreen().catch(() => {});
        } else {
          void document.exitFullscreen().catch(() => {});
        }
        return;
      }

      // Ctrl+Enter - send chat message
      if (isMeta && e.key === "Enter") {
        e.preventDefault();
        const sendButton = document.querySelector<HTMLButtonElement>("[data-aria-chat-send='true']");
        if (sendButton && !sendButton.disabled) {
          sendButton.click();
        }
        return;
      }

      // Don't trigger when typing in inputs
      const target = e.target as HTMLElement;
      if (
        target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.isContentEditable
      ) {
        return;
      }

      // Cmd/Ctrl+K is handled by CommandPalette

      // Ctrl+Space - quick action (focus goal input or start task)
      if ((e.ctrlKey || e.metaKey) && e.key === " ") {
        e.preventDefault();
        // Focus the goal input on the current page if it exists
        const goalInput = document.querySelector<HTMLInputElement>('input[placeholder*="goal"]') ||
                          document.querySelector<HTMLInputElement>('input[placeholder*="Goal"]');
        if (goalInput) {
          goalInput.focus();
        } else {
          router.push("/tasks");
        }
        return;
      }

      // Space - pause/resume active task (when not in input)
      if (e.key === " " && !e.ctrlKey && !e.metaKey) {
        const agent = useAgentStore.getState();
        if (agent.taskStatus === "running") {
          e.preventDefault();
          agent.pauseTask();
          return;
        }
        if (agent.taskStatus === "paused") {
          e.preventDefault();
          agent.resumeTask();
          return;
        }
      }

      // Escape - stop active task
      if (e.key === "Escape") {
        const agent = useAgentStore.getState();
        if (agent.taskStatus === "running" || agent.taskStatus === "paused") {
          e.preventDefault();
          agent.stopTask();
          return;
        }
        // keep default behavior when there is no active task
        return;
      }

      // Number shortcuts for navigation
      if (!e.metaKey && !e.ctrlKey && !e.altKey && shortcuts[e.key]) {
        e.preventDefault();
        shortcuts[e.key]();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [router, isAdmin]);
}
