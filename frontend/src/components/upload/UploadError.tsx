import { AlertCircle, RotateCcw } from "lucide-react";

interface UploadErrorProps {
  message?: string;
  onRetry: () => void;
}

export function UploadError({ message, onRetry }: UploadErrorProps) {
  return (
    <div className="border-2 border-dashed border-red-500/50 rounded-2xl p-8 flex flex-col items-center gap-4">
      <AlertCircle size={48} className="text-red-500" />
      <p className="text-red-400 font-medium">Processing Failed</p>
      <p className="text-gray-400 text-sm text-center max-w-sm">
        {message || "An error occurred while processing the video."}
      </p>
      <button
        onClick={onRetry}
        className="px-4 py-2 bg-bg-hover hover:bg-border rounded-lg flex items-center gap-2 transition"
      >
        <RotateCcw size={16} />
        Try Again
      </button>
    </div>
  );
}
