import { apiStream } from "./client";
import { streamResponse } from "@/utils/stream";

interface InsightsRequest {
  user_id: string;
  video_ids?: string[];
  message: string;
  thread_id?: string;
  history?: Array<{ role: string; content: string }>;
}

export async function* askQuestion(params: {
  userId: string;
  videoIds?: string[];
  question: string;
  threadId?: string;
}): AsyncGenerator<string> {
  const request: InsightsRequest = {
    user_id: params.userId,
    video_ids: params.videoIds,
    message: params.question,
    thread_id: params.threadId,
  };

  const res = await apiStream("/insights/stream", request);

  for await (const chunk of streamResponse(res)) {
    yield chunk;
  }
}
