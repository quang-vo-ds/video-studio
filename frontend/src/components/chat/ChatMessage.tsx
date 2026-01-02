import type { ChatMessage as Message } from "@/types/chat";
import { User, Bot, AlertCircle } from "lucide-react";
import clsx from "clsx";

interface Props {
  message: Message;
}

export function ChatMessage({ message }: Props) {
  const isUser = message.role === "user";
  const isError = message.isError;

  return (
    <div
      className={clsx(
        "flex gap-3 p-4",
        isUser && "bg-bg-hover",
        isError && "bg-red-900/20 border-l-2 border-red-500"
      )}
    >
      <div
        className={clsx(
          "w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0",
          isUser ? "bg-gray-700" : isError ? "bg-red-500/20" : "bg-accent/20"
        )}
      >
        {isUser ? (
          <User size={16} />
        ) : isError ? (
          <AlertCircle size={16} className="text-red-400" />
        ) : (
          <Bot size={16} className="text-accent" />
        )}
      </div>
      <div className="flex-1 min-w-0">
        <p
          className={clsx(
            "text-sm whitespace-pre-wrap",
            isError ? "text-red-300" : "text-gray-300"
          )}
        >
          {message.content}
        </p>
      </div>
    </div>
  );
}
