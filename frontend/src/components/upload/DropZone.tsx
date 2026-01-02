import { useState, useCallback } from "react";
import { Upload } from "lucide-react";

interface DropZoneProps {
  onFileSelect: (file: File) => void;
}

export function DropZone({ onFileSelect }: DropZoneProps) {
  const [dragOver, setDragOver] = useState(false);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files[0];
      if (file?.type.startsWith("video/")) {
        onFileSelect(file);
      }
    },
    [onFileSelect]
  );

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        onFileSelect(file);
      }
    },
    [onFileSelect]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={handleDrop}
      className={`
        aspect-video border-2 border-dashed rounded-2xl
        flex flex-col items-center justify-center gap-4 transition-colors
        ${
          dragOver
            ? "border-accent bg-accent/10"
            : "border-border hover:border-gray-600"
        }
      `}
    >
      <Upload size={48} className="text-gray-500" />
      <p className="text-gray-400">Drop a video or click to upload</p>
      <label className="px-4 py-2 bg-accent rounded-lg cursor-pointer hover:bg-accent-light transition">
        <span>Choose File</span>
        <input
          type="file"
          accept="video/*"
          className="hidden"
          onChange={handleFileChange}
        />
      </label>
    </div>
  );
}
