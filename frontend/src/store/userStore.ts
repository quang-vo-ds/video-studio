import { create } from "zustand";
import { persist } from "zustand/middleware";

interface UserState {
  userId: string | null;
  username: string | null;
  isAuthenticated: boolean;
  login: (username: string) => void;
  logout: () => void;
}

export const useUserStore = create<UserState>()(
  persist(
    (set) => ({
      userId: null,
      username: null,
      isAuthenticated: false,
      login: (username: string) =>
        set({
          // Use username as the user_id for simplicity
          // This ensures consistency across sessions
          userId: `user_${username}`,
          username,
          isAuthenticated: true,
        }),
      logout: () =>
        set({
          userId: null,
          username: null,
          isAuthenticated: false,
        }),
    }),
    {
      name: "user-storage",
    }
  )
);
