import type { TranscriptSegment } from "@/types/transcript";
import { apiRequest } from "./client";

interface RetrieveRequest {
  user_id: string;
  video_ids?: string[];
  query?: string;
  limit?: number | null;
  score_threshold?: number;
}

interface RetrieveResponse {
  results: Array<{
    chunk_id: string;
    video_id: string;
    start_time: number;
    end_time: number;
    score: number;
    transcripts: string[];
  }>;
  total: number;
}

export async function getTranscripts(params: {
  userId: string;
  videoIds?: string[];
  query?: string;
  limit?: number | null;
}): Promise<TranscriptSegment[]> {
  const request: RetrieveRequest = {
    user_id: params.userId,
    video_ids: params.videoIds,
    query: params.query ?? "",
    limit: params.limit,
  };

  const res = await apiRequest<RetrieveResponse>("/retrieve", {
    method: "POST",
    body: JSON.stringify(request),
  });

  return res.results.map((r) => ({
    id: r.chunk_id,
    text: r.transcripts.join(" "),
    startTime: r.start_time,
    endTime: r.end_time,
  }));
}
