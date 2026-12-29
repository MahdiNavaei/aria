import { useMutation } from "@tanstack/react-query";

type STTResult = {
  text: string;
  language: string;
  engine: string;
  duration_ms: number;
};

export function useTranscribeAudio() {
  return useMutation({
    mutationFn: async ({
      blob,
      language = "fa",
      engine = "fast",
    }: {
      blob: Blob;
      language?: string;
      engine?: "fast" | "base";
    }) => {
      const form = new FormData();
      form.append("file", blob, "recording.webm");
      const base = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const url = new URL("/api/stt/transcribe", base);
      url.searchParams.set("language", language);
      url.searchParams.set("engine", engine);

      const res = await fetch(url.toString(), {
        method: "POST",
        body: form,
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `STT request failed with status ${res.status}`);
      }
      return (await res.json()) as STTResult;
    },
  });
}
