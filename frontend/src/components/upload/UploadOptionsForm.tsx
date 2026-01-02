import { useState } from "react";
import { Film, X, Play } from "lucide-react";
import {
  DEFAULT_UPLOAD_OPTIONS,
  type UploadOptions,
} from "@/hooks/useVideoUpload";

interface UploadOptionsFormProps {
  file: File;
  onSubmit: (options: UploadOptions) => void;
  onCancel: () => void;
}

export function UploadOptionsForm({
  file,
  onSubmit,
  onCancel,
}: UploadOptionsFormProps) {
  const [options, setOptions] = useState<UploadOptions>(DEFAULT_UPLOAD_OPTIONS);
  const [detectInput, setDetectInput] = useState(
    DEFAULT_UPLOAD_OPTIONS.detectObjects.join(", ")
  );

  const handleSubmit = () => {
    const detectObjects = detectInput
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    onSubmit({ ...options, detectObjects });
  };

  return (
    <div className="border border-border rounded-2xl p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Film size={24} className="text-accent" />
          <div>
            <p className="font-medium text-white">{file.name}</p>
            <p className="text-sm text-gray-500">
              {(file.size / 1024 / 1024).toFixed(1)} MB
            </p>
          </div>
        </div>
        <button
          onClick={onCancel}
          className="p-2 hover:bg-bg-hover rounded-lg transition"
        >
          <X size={20} className="text-gray-400" />
        </button>
      </div>

      <div className="space-y-4">
        <div>
          <label className="block text-sm text-gray-400 mb-2">
            Clip Duration (seconds)
          </label>
          <input
            type="number"
            min={5}
            max={120}
            value={options.clipDuration}
            onChange={(e) =>
              setOptions((o) => ({
                ...o,
                clipDuration: Number(e.target.value),
              }))
            }
            className="w-full px-3 py-2 bg-bg-hover border border-border rounded-lg focus:outline-none focus:border-accent"
          />
          <p className="text-xs text-gray-500 mt-1">
            How long each segment should be for analysis
          </p>
        </div>

        <div>
          <label className="block text-sm text-gray-400 mb-2">
            Overlap (seconds)
          </label>
          <input
            type="number"
            min={0}
            max={30}
            value={options.overlap}
            onChange={(e) =>
              setOptions((o) => ({
                ...o,
                overlap: Number(e.target.value),
              }))
            }
            className="w-full px-3 py-2 bg-bg-hover border border-border rounded-lg focus:outline-none focus:border-accent"
          />
          <p className="text-xs text-gray-500 mt-1">
            Seconds of overlap between clips for continuity
          </p>
        </div>

        <div>
          <label className="block text-sm text-gray-400 mb-2">
            Look for (comma-separated)
          </label>
          <input
            type="text"
            value={detectInput}
            onChange={(e) => setDetectInput(e.target.value)}
            placeholder="person, text, car, ..."
            className="w-full px-3 py-2 bg-bg-hover border border-border rounded-lg focus:outline-none focus:border-accent"
          />
          <p className="text-xs text-gray-500 mt-1">
            Objects or text to detect in the video
          </p>
        </div>
      </div>

      <button
        onClick={handleSubmit}
        className="w-full py-3 bg-accent hover:bg-accent-light rounded-lg font-medium flex items-center justify-center gap-2 transition"
      >
        <Play size={20} />
        Start Processing
      </button>
    </div>
  );
}
