import { useCallback } from "react";
import { useChatStore } from "@/store/chatStore";
import { useVideoStore } from "@/store/videoStore";
import { useUserStore } from "@/store/userStore";
import { askQuestion } from "@/api/qa";

export function useChat() {
  const { video } = useVideoStore();
  const { userId } = useUserStore();
  const { addMessage, updateLastMessage, setStreaming, isStreaming } =
    useChatStore();

  const sendMessage = useCallback(
    async (content: string) => {
      if (!video || !userId || isStreaming) return;

      addMessage({
        id: crypto.randomUUID(),
        role: "user",
        content,
        timestamp: Date.now(),
      });
      addMessage({
        id: crypto.randomUUID(),
        role: "assistant",
        content: "",
        timestamp: Date.now(),
      });
      setStreaming(true);

      let response = "";
      try {
        for await (const chunk of askQuestion({
          userId,
          videoIds: [video.id],
          question: content,
          threadId: video.id,
        })) {
          response += chunk;
          updateLastMessage(response);
        }
        // If no response was received, show a generic error
        if (!response) {
          updateLastMessage(
            "Sorry, I couldn't process your request. Please try again.",
            true
          );
        }
      } catch (error) {
        console.error("Chat error:", error);
        const errorMessage =
          error instanceof Error
            ? error.message
            : "An unexpected error occurred";
        updateLastMessage(
          `Error: ${errorMessage}. Please check if the inference server is running and try again.`,
          true
        );
      } finally {
        setStreaming(false);
      }
    },
    [video, userId, isStreaming, addMessage, updateLastMessage, setStreaming]
  );

  return { sendMessage, isStreaming };
}
