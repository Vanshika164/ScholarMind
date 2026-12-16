import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { Navbar } from "./components/Navbar";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AuthPage } from "./pages/AuthPage";
import { LandingPage } from "./pages/LandingPage";
import { WorkspacePage } from "./pages/WorkspacePage";

function AppShell() {
  const { user, loading } = useAuth();
  const [view, setView] = useState<"landing" | "auth" | "workspace">("landing");

  useEffect(() => {
    if (!loading && user && view === "auth") {
      setView("workspace");
    }
  }, [user, loading, view]);

  const handleNavigate = (target: "landing" | "auth" | "workspace") => {
    if (target === "workspace" && !user) {
      setView("auth");
      return;
    }
    setView(target);
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F7F6F2] text-stone-600">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-teal-700" />
        Loading ScholarMind...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F7F6F2] text-stone-900">
      <Navbar currentView={view} onNavigate={handleNavigate} />
      {view === "landing" && (
        <LandingPage onGetStarted={() => handleNavigate(user ? "workspace" : "auth")} />
      )}
      {view === "auth" && <AuthPage onSuccess={() => setView("workspace")} />}
      {view === "workspace" && (user ? <WorkspacePage /> : <AuthPage onSuccess={() => setView("workspace")} />)}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
