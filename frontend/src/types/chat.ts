export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceCitation[];
  timestamp: number;
  isError?: boolean;
}

export interface SourceCitation {
  chunkId: string;
  startTime: number;
  endTime: number;
  text: string;
  score: number;
}
