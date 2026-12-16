import { BookOpen, LogOut, User as UserIcon } from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface NavbarProps {
  onNavigate: (view: "landing" | "auth" | "workspace") => void;
  currentView: "landing" | "auth" | "workspace";
}

export function Navbar({ onNavigate, currentView }: NavbarProps) {
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-40 border-b border-stone-200/90 bg-[#F7F6F2]/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <button
          onClick={() => onNavigate("landing")}
          className="flex items-center gap-2.5 text-left transition hover:opacity-80"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-700 text-white shadow-sm">
            <BookOpen className="h-4.5 w-4.5" />
          </div>
          <div>
            <span className="font-serif text-lg font-semibold tracking-tight text-stone-900">
              ScholarMind
            </span>
            <p className="hidden text-[11px] text-stone-500 sm:block">
              Autonomous Research & Citation Assistant
            </p>
          </div>
        </button>

        <nav className="flex items-center gap-2.5">
          {user ? (
            <>
              <button
                onClick={() => onNavigate("workspace")}
                className={`rounded-lg px-3.5 py-2 text-xs font-medium transition ${
                  currentView === "workspace"
                    ? "bg-teal-50 text-teal-800 ring-1 ring-teal-700/20"
                    : "text-stone-600 hover:bg-stone-200/60 hover:text-stone-900"
                }`}
              >
                Workspace
              </button>
              <div className="hidden items-center gap-2 rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs text-stone-700 sm:flex">
                <UserIcon className="h-3.5 w-3.5 text-stone-400" />
                <span className="font-medium">{user.full_name}</span>
              </div>
              <button
                onClick={() => {
                  logout();
                  onNavigate("landing");
                }}
                className="flex items-center gap-1.5 rounded-lg border border-stone-200 bg-white px-3 py-2 text-xs font-medium text-stone-600 transition hover:border-red-200 hover:bg-red-50 hover:text-red-700"
                title="Sign out"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Sign out</span>
              </button>
            </>
          ) : (
            <>
              <button
                onClick={() => onNavigate("auth")}
                className="rounded-lg px-3.5 py-2 text-xs font-medium text-stone-700 transition hover:bg-stone-200/60"
              >
                Sign in
              </button>
              <button
                onClick={() => onNavigate("auth")}
                className="rounded-lg bg-teal-700 px-4 py-2 text-xs font-medium text-white shadow-sm transition hover:bg-teal-800"
              >
                Get started
              </button>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
