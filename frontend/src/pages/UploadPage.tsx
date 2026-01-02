import { useCallback, useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { LogOut } from "lucide-react";
import { useVideoUpload, type UploadOptions } from "@/hooks/useVideoUpload";
import { useVideoStore } from "@/store/videoStore";
import { useUserStore } from "@/store/userStore";
import { listVideos, getVideoUrl, type VideoItem } from "@/api/video";
import {
  DropZone,
  UploadOptionsForm,
  UploadProgress,
  UploadError,
  VideoList,
} from "@/components/upload";
import { LoginModal } from "@/components/auth";

export function UploadPage() {
  const navigate = useNavigate();
  const { upload: uploadProgress, setUpload, setVideo } = useVideoStore();
  const { userId, username, isAuthenticated, login, logout } = useUserStore();
  const { upload } = useVideoUpload();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previousVideos, setPreviousVideos] = useState<VideoItem[]>([]);
  const [loadingVideos, setLoadingVideos] = useState(true);

  // Load previous videos on mount or when userId changes
  useEffect(() => {
    if (!isAuthenticated || !userId) {
      setLoadingVideos(false);
      return;
    }

    async function loadVideos() {
      try {
        const videos = await listVideos(userId!);
        setPreviousVideos(videos);
      } catch (error) {
        console.error("Failed to load videos:", error);
      } finally {
        setLoadingVideos(false);
      }
    }
    setLoadingVideos(true);
    loadVideos();
  }, [userId, isAuthenticated]);

  const handleLogin = useCallback(
    (username: string) => {
      login(username);
    },
    [login]
  );

  const handleLogout = useCallback(() => {
    logout();
    setPreviousVideos([]);
  }, [logout]);

  const handleOpenVideo = useCallback(
    (videoId: string) => {
      if (!userId) return;
      const videoUrl = getVideoUrl(userId, videoId);
      setVideo({
        id: videoId,
        name: `Video ${videoId.slice(0, 8)}`,
        url: videoUrl,
      });
      navigate(`/video/${videoId}`);
    },
    [navigate, setVideo, userId]
  );

  const handleFileSelect = useCallback((file: File) => {
    if (file.type.startsWith("video/")) {
      setSelectedFile(file);
    }
  }, []);

  const handleStartUpload = useCallback(
    (options: UploadOptions) => {
      if (!selectedFile) return;
      upload(selectedFile, options);
    },
    [selectedFile, upload]
  );

  const handleCancel = useCallback(() => {
    setSelectedFile(null);
  }, []);

  const handleRetry = useCallback(() => {
    setUpload({ status: "idle", progress: 0, message: undefined });
  }, [setUpload]);

  const isProcessing =
    uploadProgress.status === "uploading" ||
    uploadProgress.status === "processing";

  const isError = uploadProgress.status === "error";

  // Show login modal if not authenticated
  if (!isAuthenticated) {
    return <LoginModal onLogin={handleLogin} />;
  }

  return (
    <div className="h-full overflow-y-auto p-8">
      <div className="max-w-xl mx-auto space-y-8">
        {/* User Header */}
        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-400">
            Logged in as{" "}
            <span className="text-accent font-medium">{username}</span>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center gap-2 px-3 py-1.5 text-sm text-gray-400 hover:text-white hover:bg-bg-hover rounded-lg transition"
          >
            <LogOut size={16} />
            Switch User
          </button>
        </div>

        {/* Upload Section */}
        <div>
          {isError ? (
            <UploadError
              message={uploadProgress.message}
              onRetry={handleRetry}
            />
          ) : isProcessing ? (
            <UploadProgress
              status={uploadProgress.status as "uploading" | "processing"}
              progress={uploadProgress.progress}
              message={uploadProgress.message}
            />
          ) : selectedFile ? (
            <UploadOptionsForm
              file={selectedFile}
              onSubmit={handleStartUpload}
              onCancel={handleCancel}
            />
          ) : (
            <DropZone onFileSelect={handleFileSelect} />
          )}
        </div>

        {/* Previous Videos Section */}
        {!isProcessing && !selectedFile && (
          <VideoList
            videos={previousVideos}
            loading={loadingVideos}
            onOpenVideo={handleOpenVideo}
          />
        )}
      </div>
    </div>
  );
}
