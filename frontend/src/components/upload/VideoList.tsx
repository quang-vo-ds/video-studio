import { Video, Play, Loader2 } from "lucide-react";
import type { VideoItem } from "@/api/video";

interface VideoListProps {
  videos: VideoItem[];
  loading: boolean;
  onOpenVideo: (videoId: string) => void;
}

export function VideoList({ videos, loading, onOpenVideo }: VideoListProps) {
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-medium text-gray-300">Previous Videos</h2>
      {loading ? (
        <div className="flex items-center justify-center py-8">
          <Loader2 size={24} className="text-gray-500 animate-spin" />
        </div>
      ) : videos.length === 0 ? (
        <p className="text-gray-500 text-sm py-4">
          No videos uploaded yet. Upload your first video above!
        </p>
      ) : (
        <div className="grid gap-3">
          {videos.map((video) => (
            <button
              key={video.video_id}
              onClick={() => onOpenVideo(video.video_id)}
              className="flex items-center gap-4 p-4 bg-bg-card border border-border rounded-xl hover:border-accent/50 hover:bg-bg-hover transition text-left"
            >
              <div className="p-3 bg-bg-hover rounded-lg">
                <Video size={20} className="text-accent" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-white truncate">
                  {video.video_id.slice(0, 8)}...
                </p>
                <p className="text-sm text-gray-500">
                  {video.chunk_count} segments
                </p>
              </div>
              <Play size={16} className="text-gray-400" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
