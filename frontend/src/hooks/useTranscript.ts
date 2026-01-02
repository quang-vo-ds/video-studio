import { useState, useCallback } from "react";
import type { TranscriptSegment } from "@/types/transcript";
import { useVideoStore } from "@/store/videoStore";
import { useUserStore } from "@/store/userStore";
import { getTranscripts } from "@/api/transcript";

export function useTranscript() {
  const { video } = useVideoStore();
  const { userId } = useUserStore();
  const [segments, setSegments] = useState<TranscriptSegment[]>([]);
  const [loading, setLoading] = useState(false);

  const search = useCallback(
    async (query: string) => {
      if (!video || !userId) return;
      setLoading(true);
      try {
        const results = await getTranscripts({
          userId,
          videoIds: [video.id],
          query,
          limit: 10,
        });
        setSegments(results);
      } finally {
        setLoading(false);
      }
    },
    [video, userId]
  );

  // Load all transcripts for a video (empty query)
  const loadAll = useCallback(async () => {
    if (!video || !userId) return;
    setLoading(true);
    try {
      const results = await getTranscripts({
        userId,
        videoIds: [video.id],
        query: "",
        limit: null, // No limit - get all chunks
      });
      setSegments(results);
    } finally {
      setLoading(false);
    }
  }, [video, userId]);

  return { segments, loading, search, loadAll };
}
