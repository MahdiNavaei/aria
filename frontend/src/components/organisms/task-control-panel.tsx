"use client";

import React, { useEffect, useRef, useState } from "react";
import { cn } from "@/lib/utils";
import { StatusBadge } from "@/components/atoms/status-badge";
import { Play, Pause, Square, Loader2, Mic } from "lucide-react";
import type { TaskStatus } from "@/stores/agent-store";
import { useAgentStore } from "@/stores/agent-store";
import { useI18n } from "@/lib/i18n/client";
import { useTranscribeAudio } from "@/hooks/use-stt";
import { useSystemHealth } from "@/hooks/use-metrics";
import { isTaskStartBlockedByMcp } from "@/lib/mcp/ui-helpers";

interface TaskControlPanelProps {
  status: TaskStatus;
  goal: string;
  elapsedTime?: string;
  currentStep?: string;
  progress?: number;
  onStart: (goal: string, domain?: "auto" | "job_apply" | "cursor" | "desktop" | "generic") => { success: boolean; reason?: string };
  onPause: () => { success: boolean; reason?: string };
  onResume: () => { success: boolean; reason?: string };
  onStop: () => { success: boolean; reason?: string };
  className?: string;
}

export function TaskControlPanel({
  status, goal, elapsedTime, currentStep, progress, onStart, onPause, onResume, onStop, className,
}: TaskControlPanelProps) {
  const [goalInput, setGoalInput] = useState("");
  const [selectedDomain, setSelectedDomain] = useState<"auto" | "job_apply" | "cursor" | "desktop" | "generic">("auto");
  const [showStopConfirm, setShowStopConfirm] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const transcribeAudio = useTranscribeAudio();
  const connectionState = useAgentStore((s) => s.connectionState);
  const taskLastResponse = useAgentStore((s) => s.taskLastResponse);
  const wsConnected = connectionState === "connected";
  const { data: systemHealth } = useSystemHealth();
  const { t, locale } = useI18n();

  const mcpStatus = systemHealth?.mcp || "unknown";
  const mcpDetails = systemHealth?.mcp_details;
  const goalForCheck = goalInput.trim().toLowerCase();
  const mcpUnavailableForSelection = isTaskStartBlockedByMcp({
    selectedDomain,
    goal: goalForCheck,
    mcpStatus,
  });
  const startDisabled =
    goalInput.trim().length < 3 ||
    !wsConnected;

  const stopMediaStream = () => {
    if (mediaStreamRef.current) {
      for (const track of mediaStreamRef.current.getTracks()) {
        track.stop();
      }
      mediaStreamRef.current = null;
    }
  };

  useEffect(() => () => {
    if (mediaStreamRef.current) {
      for (const track of mediaStreamRef.current.getTracks()) {
        track.stop();
      }
      mediaStreamRef.current = null;
    }
  }, []);

  const handleStart = () => {
    const trimmed = goalInput.trim();
    if (trimmed.length >= 3) {
      if (!wsConnected) {
        setActionError(t("task.connect_ws_first", "WebSocket is not connected yet. Connect WS first."));
        return;
      }
      const result = onStart(trimmed, selectedDomain);
      if (result.success) {
        setGoalInput("");
        setActionError(null);
      } else {
        setActionError(result.reason ?? t("task.start_failed", "Failed to start task"));
      }
    }
  };

  const handleStop = () => {
    setShowStopConfirm(true);
  };

  const confirmStop = () => {
    const result = onStop();
    if (!result.success) {
      setActionError(result.reason ?? t("task.stop_failed", "Failed to stop task"));
    } else {
      setActionError(null);
    }
    setShowStopConfirm(false);
  };

  const handlePause = () => {
    const result = onPause();
    if (!result.success) {
      setActionError(result.reason ?? t("task.pause_failed", "Failed to pause task"));
      return;
    }
    setActionError(null);
  };

  const handleResume = () => {
    const result = onResume();
    if (!result.success) {
      setActionError(result.reason ?? t("task.resume_failed", "Failed to resume task"));
      return;
    }
    setActionError(null);
  };

  const handleVoiceToggle = async () => {
    if (isRecording) {
      mediaRecorderRef.current?.stop();
      setIsRecording(false);
      return;
    }

    if (typeof window === "undefined" || !navigator.mediaDevices || typeof MediaRecorder === "undefined") {
      setActionError(t("task.voice_not_supported", "Voice input is not available in this browser."));
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        try {
          const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
          if (blob.size === 0) {
            setActionError(t("task.no_audio_captured", "No audio captured."));
            return;
          }
          const result = await transcribeAudio.mutateAsync({
            blob,
            language: locale === "fa" ? "fa" : "en",
            engine: "fast",
          });
          setGoalInput((prev) => (prev ? `${prev} ${result.text}`.trim() : result.text));
          setActionError(null);
        } catch (exc) {
          setActionError(exc instanceof Error ? exc.message : t("task.voice_transcription_failed", "Voice transcription failed"));
        } finally {
          stopMediaStream();
          mediaRecorderRef.current = null;
          chunksRef.current = [];
        }
      };

      recorder.start();
      setIsRecording(true);
      setActionError(null);
    } catch (exc) {
      stopMediaStream();
      setActionError(exc instanceof Error ? exc.message : t("task.microphone_access_failed", "Unable to access microphone"));
    }
  };

  return (
    <div className={cn("rounded-lg border border-border bg-card p-4", className)}>
      {/* Idle state - show goal input */}
      {(status === "idle" || status === "completed" || status === "failed") && (
        <div>
          {status === "completed" && taskLastResponse && (
            <div className="mb-3 rounded-md bg-muted/50 px-3 py-2 text-sm">
              <span className="text-muted-foreground">{t("task.result", "Result")}: </span>
              <span className="whitespace-pre-wrap text-foreground">{taskLastResponse}</span>
            </div>
          )}
          <div className="grid grid-cols-[minmax(0,1fr)_auto_auto] gap-2 lg:flex lg:items-stretch">
            <select
              value={selectedDomain}
              onChange={(e) => setSelectedDomain(e.target.value as "auto" | "job_apply" | "cursor" | "desktop" | "generic")}
              className="min-w-0 w-full lg:w-32 bg-secondary rounded-md px-2 py-2 text-xs border border-border focus:border-primary focus:outline-none"
              aria-label={t("task.execution_domain", "Execution domain")}
            >
              <option value="auto">{t("task.domain.auto", "Auto")}</option>
              <option value="job_apply">{t("task.domain.job_apply", "Job")}</option>
              <option value="cursor">{t("task.domain.cursor", "Cursor")}</option>
              <option value="desktop">{t("task.domain.desktop", "Desktop")}</option>
              <option value="generic">{t("task.domain.generic", "Generic")}</option>
            </select>
            <input
              type="text"
              value={goalInput}
              onChange={(e) => setGoalInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleStart()}
              placeholder={t(
                "task.goal_placeholder",
                "Enter your goal (e.g., apply to jobs, open Excel, refactor a repo)",
              )}
              aria-label={t("task.goal", "Task goal")}
              className="col-span-3 row-start-1 min-w-0 w-full lg:flex-1 bg-secondary rounded-md px-3 py-2 text-sm placeholder:text-muted-foreground/50 border border-border focus:border-primary focus:outline-none"
            />
            <button
              onClick={handleStart}
              disabled={startDisabled}
              className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <Play className="w-4 h-4" />
              {t("task.start", "Start")}
            </button>
            <button
              type="button"
              onClick={handleVoiceToggle}
              disabled={transcribeAudio.isPending}
              className={cn(
                "flex items-center justify-center px-3 py-2 rounded-md text-sm border transition-colors",
              isRecording
                  ? "bg-red-500/10 text-red-400 border-red-500/30"
                  : "bg-secondary text-foreground border-border hover:bg-accent",
              )}
              aria-label={t("task.voice_input", "Voice input")}
              title={isRecording ? t("task.stop_recording", "Stop recording") : t("task.voice_input", "Voice input")}
            >
              {transcribeAudio.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Mic className="w-4 h-4" />}
            </button>
          </div>
          {!wsConnected && (
            <div className="mt-2 text-xs text-amber-400">
              {t("task.connect_ws_first", "WebSocket is not connected yet. Connect WS first.")}
            </div>
          )}
          {mcpUnavailableForSelection && (
            <div className="mt-2 text-xs text-amber-400">
              MCP {t("task.mcp_required", "required for this task domain")}:{" "}
              {t("task.mcp_autoconnect_hint", "task start continues; backend will auto-connect MCP when possible.")}{" "}
              {mcpDetails?.last_error_code ? `(${mcpDetails.last_error_code})` : ""}
            </div>
          )}
          {mcpStatus !== "connected" && !mcpUnavailableForSelection && (
            <div className="mt-2 text-xs text-muted-foreground">
              {t("task.mcp_optional_warning", "MCP is disconnected; desktop automation tasks will be blocked.")}
            </div>
          )}
          {actionError && <div className="mt-2 text-xs text-red-400">{actionError}</div>}
        </div>
      )}

      {/* Running/Paused/Blocked state */}
      {(status === "running" || status === "paused" || status === "blocked") && (
        <div>
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <StatusBadge status={status} />
              <span className="text-sm text-muted-foreground truncate max-w-xs">{goal}</span>
            </div>
            {elapsedTime && <span className="text-xs text-muted-foreground font-mono">{elapsedTime}</span>}
          </div>

          {currentStep && (
            <div className="text-xs text-muted-foreground mb-2">{currentStep}</div>
          )}

          {progress !== undefined && (
            <div className="w-full h-1.5 rounded-full bg-muted overflow-hidden mb-3">
              <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${progress}%` }} />
            </div>
          )}

          <div className="flex gap-2">
            {status === "running" && (
              <>
                <button onClick={handlePause} className="flex items-center gap-1.5 px-3 py-1.5 bg-secondary text-foreground rounded-md text-sm hover:bg-secondary/80 transition-colors">
                  <Pause className="w-3.5 h-3.5" /> {t("task.pause", "Pause")}
                </button>
                <button onClick={handleStop} className="flex items-center gap-1.5 px-3 py-1.5 bg-red-500/10 text-red-400 border border-red-500/20 rounded-md text-sm hover:bg-red-500/20 transition-colors">
                  <Square className="w-3.5 h-3.5" /> {t("task.stop", "Stop")}
                </button>
              </>
            )}
            {status === "paused" && (
              <>
                <button onClick={handleResume} className="flex items-center gap-1.5 px-3 py-1.5 bg-primary text-primary-foreground rounded-md text-sm hover:bg-primary/90 transition-colors">
                  <Play className="w-3.5 h-3.5" /> {t("task.resume", "Resume")}
                </button>
                <button onClick={handleStop} className="flex items-center gap-1.5 px-3 py-1.5 bg-red-500/10 text-red-400 border border-red-500/20 rounded-md text-sm hover:bg-red-500/20 transition-colors">
                  <Square className="w-3.5 h-3.5" /> {t("task.stop", "Stop")}
                </button>
              </>
            )}
            {status === "blocked" && (
              <div className="text-sm text-amber-400 flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" />
                {t("task.status.blocked", "Waiting for Human")}
              </div>
            )}
          </div>
          {actionError && <div className="mt-2 text-xs text-red-400">{actionError}</div>}
        </div>
      )}

      {/* Stop confirmation dialog */}
      {showStopConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-card border border-border rounded-lg p-6 max-w-sm mx-4">
            <h3 className="font-semibold mb-2">{t("task.stop_confirm_title", "Stop Task?")}</h3>
            <p className="text-sm text-muted-foreground mb-4">
              {t("task.stop_confirm_message", "Are you sure you want to stop this task? Progress will be saved.")}
            </p>
            <div className="flex gap-2 justify-end">
              <button onClick={() => setShowStopConfirm(false)} className="px-3 py-1.5 text-sm bg-secondary rounded-md hover:bg-secondary/80 transition-colors">
                {t("task.cancel", "Cancel")}
              </button>
              <button onClick={confirmStop} className="px-3 py-1.5 text-sm bg-red-500 text-white rounded-md hover:bg-red-600 transition-colors">
                {t("task.stop", "Stop")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
