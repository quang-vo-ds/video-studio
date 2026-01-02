import { useEffect, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useVideoStore } from "@/store/videoStore";
import { useSeekVideo } from "@/hooks/useSeekVideo";
import { useTranscript } from "@/hooks/useTranscript";
import { SplitView } from "@/components/layout/SplitView";
import { VideoPlayer } from "@/components/video/VideoPlayer";
import { Transcript } from "@/components/video/Transcript";
import { ChatPanel } from "@/components/chat/ChatPanel";

export function VideoNotebookPage() {
  const { id: _id } = useParams();
  const navigate = useNavigate();
  const { video } = useVideoStore();
  const { videoRef, seek } = useSeekVideo();
  const { segments, loading, loadAll } = useTranscript();

  useEffect(() => {
    if (!video) navigate("/");
  }, [video, navigate]);

  // Load transcripts when video is available
  useEffect(() => {
    if (video) {
      loadAll();
    }
  }, [video, loadAll]);

  const handleSeek = useCallback(
    (time: number) => {
      seek(time);
    },
    [seek]
  );

  if (!video) return null;

  return (
    <SplitView
      left={
        <div className="h-full flex flex-col">
          <div className="flex-shrink-0">
            <VideoPlayer ref={videoRef} />
          </div>
          <div className="flex-1 overflow-y-auto border-t border-border">
            <div className="p-4 border-b border-border">
              <h2 className="font-semibold">Transcript</h2>
            </div>
            {loading ? (
              <p className="text-gray-500 text-sm p-4">
                Loading transcripts...
              </p>
            ) : (
              <Transcript segments={segments} onSeek={handleSeek} />
            )}
          </div>
        </div>
      }
      right={<ChatPanel />}
    />
  );
}
