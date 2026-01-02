import { useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useVideoStore } from "@/store/videoStore";
import { useUserStore } from "@/store/userStore";
import { uploadVideo, ingestVideo } from "@/api/video";

export interface UploadOptions {
  clipDuration: number; // chunk_length in seconds
  overlap: number; // overlap in seconds
  detectObjects: string[]; // prompts - what to look for
}

export const DEFAULT_UPLOAD_OPTIONS: UploadOptions = {
  clipDuration: 30,
  overlap: 5,
  detectObjects: ["person", "text"],
};

export function useVideoUpload() {
  const navigate = useNavigate();
  const { setVideo, setUpload } = useVideoStore();
  const { userId } = useUserStore();

  const upload = useCallback(
    async (file: File, options: UploadOptions = DEFAULT_UPLOAD_OPTIONS) => {
      if (!userId) {
        setUpload({ status: "error", message: "Please log in first" });
        return;
      }

      setUpload({ status: "uploading", progress: 0 });

      try {
        // Step 1: Upload video to server
        const uploadResult = await uploadVideo(file, userId, (progress) => {
          setUpload({ progress: progress * 0.5 }); // 0-50% for upload
        });

        const { video_id, video_path, output_dir, localUrl } = uploadResult;

        // Step 2: Ingest video to vector store
        setUpload({
          status: "processing",
          progress: 50,
          message: "Analyzing video... This may take several minutes.",
        });

        await ingestVideo({
          userId,
          videoId: video_id,
          videoPath: video_path,
          outputDir: output_dir,
          chunkLength: options.clipDuration,
          overlap: options.overlap,
          prompts: options.detectObjects,
        });

        setUpload({ status: "done", progress: 100 });
        setVideo({ id: video_id, name: file.name, url: localUrl });
        navigate(`/video/${video_id}`);
      } catch (error) {
        console.error("Upload/Ingestion failed:", error);
        const message =
          error instanceof Error ? error.message : "Processing failed";
        setUpload({ status: "error", message });
      }
    },
    [navigate, setVideo, setUpload, userId]
  );

  return { upload };
}
