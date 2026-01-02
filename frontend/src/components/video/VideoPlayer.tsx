import { forwardRef } from "react";
import { useVideoStore } from "@/store/videoStore";

export const VideoPlayer = forwardRef<HTMLVideoElement>((_, ref) => {
  const { video } = useVideoStore();

  if (!video) return null;

  return (
    <div className="flex items-center justify-center bg-black p-4">
      <video
        ref={ref}
        src={video.url}
        controls
        playsInline
        className="w-full max-h-[50vh] object-contain"
      />
    </div>
  );
});
