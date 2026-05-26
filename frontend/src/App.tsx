import { useState, useEffect } from "react";
import AuthView from "./components/AuthView";
import Dashboard from "./components/Dashboard";
import { usersApi, clearAuth } from "./library/api";

export default function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("access_token"));
  const [userId, setUserId] = useState<number | null>(null);

  useEffect(() => {
    function handleExpired() {
      setToken(null);
      setUserId(null);
    }
    window.addEventListener("auth:expired", handleExpired);
    return () => window.removeEventListener("auth:expired", handleExpired);
  }, []);

  useEffect(() => {
    if (!token) { setUserId(null); return; }
    usersApi.getProfile()
      .then(p => setUserId(p.user_id))
      .catch(() => { clearAuth(); setToken(null); });
  }, [token]);

  useEffect(() => {
    document.title = token ? "EventSync | Dashboard" : "EventSync | Sign In";
  }, [token]);

  function handleAuth(newToken: string) {
    setToken(newToken);
  }

  function handleLogout() {
    clearAuth();
    setToken(null);
    setUserId(null);
  }

  if (!token) return <AuthView onAuth={handleAuth} />;
  return <Dashboard userId={userId} onLogout={handleLogout} />;
}
