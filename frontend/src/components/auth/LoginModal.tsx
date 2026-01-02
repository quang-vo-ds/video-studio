import { useState } from "react";
import { User, LogIn } from "lucide-react";

interface LoginModalProps {
  onLogin: (username: string) => void;
}

export function LoginModal({ onLogin }: LoginModalProps) {
  const [username, setUsername] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const trimmed = username.trim().toLowerCase();

    // Validate username
    if (trimmed.length < 3) {
      setError("Username must be at least 3 characters");
      return;
    }
    if (trimmed.length > 20) {
      setError("Username must be 20 characters or less");
      return;
    }
    if (!/^[a-z0-9_]+$/.test(trimmed)) {
      setError("Username can only contain letters, numbers, and underscores");
      return;
    }

    onLogin(trimmed);
  };

  return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50">
      <div className="bg-bg-card border border-border rounded-2xl p-8 w-full max-w-md mx-4">
        <div className="flex flex-col items-center gap-4 mb-6">
          <div className="p-4 bg-accent/20 rounded-full">
            <User size={32} className="text-accent" />
          </div>
          <div className="text-center">
            <h2 className="text-xl font-semibold text-white">
              Welcome to Video Studio
            </h2>
            <p className="text-gray-400 text-sm mt-1">
              Enter your username to access your videos
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm text-gray-400 mb-2">Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => {
                setUsername(e.target.value);
                setError("");
              }}
              placeholder="Enter your username"
              className="w-full px-4 py-3 bg-bg-hover border border-border rounded-lg focus:outline-none focus:border-accent text-white"
              autoFocus
            />
            {error && <p className="text-red-400 text-sm mt-2">{error}</p>}
            <p className="text-xs text-gray-500 mt-2">
              Use the same username to access your videos across sessions
            </p>
          </div>

          <button
            type="submit"
            className="w-full py-3 bg-accent hover:bg-accent-light rounded-lg font-medium flex items-center justify-center gap-2 transition"
          >
            <LogIn size={20} />
            Continue
          </button>
        </form>
      </div>
    </div>
  );
}
