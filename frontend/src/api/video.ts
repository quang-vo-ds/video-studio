const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

interface UploadResponse {
  video_id: string;
  video_path: string;
  output_dir: string;
  message: string;
}

interface IngestRequest {
  user_id: string;
  video_id: string;
  video_path: string;
  output_dir: string;
  chunk_length?: number;
  overlap?: number;
  prompts?: string[];
}

interface IngestResponse {
  video_id: string;
  chunks_count: number;
  message: string;
}

export interface VideoItem {
  video_id: string;
  chunk_count: number;
}

interface VideosResponse {
  videos: VideoItem[];
  total: number;
}

export async function listVideos(userId: string): Promise<VideoItem[]> {
  const res = await fetch(
    `${API_BASE}/retrieve/videos?user_id=${encodeURIComponent(userId)}`
  );

  if (!res.ok) {
    throw new Error(`Failed to list videos: ${res.status}`);
  }

  const data: VideosResponse = await res.json();
  return data.videos;
}

export function getVideoUrl(userId: string, videoId: string): string {
  return `${API_BASE}/files/video/${encodeURIComponent(
    userId
  )}/${encodeURIComponent(videoId)}`;
}

export function getKeyframeUrl(objectPath: string): string {
  return `${API_BASE}/files/keyframe/${objectPath}`;
}

export async function uploadVideo(
  file: File,
  userId: string,
  onProgress?: (pct: number) => void
): Promise<UploadResponse & { localUrl: string }> {
  // Create local URL for immediate playback
  const localUrl = URL.createObjectURL(file);

  // Upload to server
  const formData = new FormData();
  formData.append("file", file);
  formData.append("user_id", userId);

  const xhr = new XMLHttpRequest();

  const uploadPromise = new Promise<UploadResponse>((resolve, reject) => {
    xhr.upload.addEventListener("progress", (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress((e.loaded / e.total) * 100);
      }
    });

    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        reject(new Error(`Upload failed: ${xhr.status}`));
      }
    });

    xhr.addEventListener("error", () => reject(new Error("Upload failed")));
    xhr.open("POST", `${API_BASE}/files/upload`);
    xhr.send(formData);
  });

  const response = await uploadPromise;
  return { ...response, localUrl };
}

export async function ingestVideo(params: {
  userId: string;
  videoId: string;
  videoPath: string;
  outputDir: string;
  chunkLength?: number;
  overlap?: number;
  prompts?: string[];
}): Promise<IngestResponse> {
  const request: IngestRequest = {
    user_id: params.userId,
    video_id: params.videoId,
    video_path: params.videoPath,
    output_dir: params.outputDir,
    chunk_length: params.chunkLength,
    overlap: params.overlap,
    prompts: params.prompts,
  };

  // Use AbortController with long timeout for ingestion (60 minutes)
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 60 * 60 * 1000);

  try {
    const res = await fetch(`${API_BASE}/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal: controller.signal,
    });

    if (!res.ok) {
      const errorText = await res.text();
      throw new Error(`Ingestion failed: ${res.status} - ${errorText}`);
    }

    return res.json();
  } finally {
    clearTimeout(timeoutId);
  }
}
