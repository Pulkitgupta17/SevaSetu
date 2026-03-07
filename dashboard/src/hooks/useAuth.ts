import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface User {
  id: string;
  name: string;
  username: string;
  role: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      isAuthenticated: false,

      login: async (username: string, password: string) => {
        // Demo authentication - replace with real API call for production
        const validUser = import.meta.env.VITE_DEMO_USERNAME;
        const validPass = import.meta.env.VITE_DEMO_PASSWORD;
        if (username === validUser && password === validPass) {
          const user: User = {
            id: 'demo-user-1',
            name: 'Demo ASHA Worker',
            username: 'demo',
            role: 'ASHA Worker'
          };
          set({ user, isAuthenticated: true });
        } else {
          throw new Error('Invalid credentials');
        }
      },

      logout: () => {
        set({ user: null, isAuthenticated: false });
      }
    }),
    {
      name: 'sevasetu-auth'
    }
  )
);
