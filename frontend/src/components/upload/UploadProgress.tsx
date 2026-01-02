import { Film } from "lucide-react";

interface UploadProgressProps {
  status: "uploading" | "processing";
  progress: number;
  message?: string;
}

export function UploadProgress({
  status,
  progress,
  message,
}: UploadProgressProps) {
  return (
    <div className="border-2 border-dashed border-accent/50 rounded-2xl p-8 flex flex-col items-center gap-4">
      <Film size={48} className="text-accent animate-pulse" />
      <p className="text-gray-400 text-center">
        {status === "processing"
          ? message || "Processing video..."
          : `Uploading... ${Math.round(progress)}%`}
      </p>
      <div className="w-48 h-1 bg-bg-hover rounded-full overflow-hidden">
        <div
          className="h-full bg-accent transition-all"
          style={{ width: `${progress}%` }}
        />
      </div>
      {status === "processing" && (
        <p className="text-xs text-gray-500">
          This may take several minutes depending on video length
        </p>
      )}
    </div>
  );
}
