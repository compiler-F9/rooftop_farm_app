import React, { useState } from "react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import OwnerAuthForm from "./components/OwnerAuthForm";
import WorkerLoginForm from "./components/WorkerLoginForm";
import ShedLogForm from "./components/ShedLogForm";
import WorkerManagement from "./components/WorkerManagement";

function AuthGate() {
  const [loginMode, setLoginMode] = useState("owner"); // "owner" | "worker"
  return loginMode === "owner" ? (
    <OwnerAuthForm onSwitchToWorker={() => setLoginMode("worker")} />
  ) : (
    <WorkerLoginForm onSwitchToOwner={() => setLoginMode("owner")} />
  );
}

function OwnerShell() {
  const { session, logout } = useAuth();
  const [tab, setTab] = useState("logs"); // "logs" | "workers"

  return (
    <div>
      <div className="max-w-md mx-auto px-4 pt-4 flex items-center justify-between">
        <div>
          <p className="text-xs text-slate-400">Signed in as owner</p>
          <p className="font-semibold text-slate-800">{session.farmName}</p>
        </div>
        <button onClick={logout} className="text-sm font-semibold text-rose-600">
          Log out
        </button>
      </div>

      <div className="max-w-md mx-auto px-4 pt-4">
        <div className="flex bg-slate-100 rounded-xl p-1">
          <button
            onClick={() => setTab("logs")}
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${
              tab === "logs" ? "bg-white text-emerald-700 shadow-sm" : "text-slate-500"
            }`}
          >
            Daily Logs
          </button>
          <button
            onClick={() => setTab("workers")}
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${
              tab === "workers" ? "bg-white text-emerald-700 shadow-sm" : "text-slate-500"
            }`}
          >
            Workers
          </button>
        </div>
      </div>

      {tab === "logs" ? <ShedLogForm /> : <WorkerManagement />}
    </div>
  );
}

function WorkerShell() {
  const { session, logout } = useAuth();
  return (
    <div>
      <div className="max-w-md mx-auto px-4 pt-4 flex items-center justify-between">
        <div>
          <p className="text-xs text-slate-400">Signed in as worker</p>
          <p className="font-semibold text-slate-800">{session.workerName}</p>
        </div>
        <button onClick={logout} className="text-sm font-semibold text-rose-600">
          Log out
        </button>
      </div>
      <ShedLogForm />
    </div>
  );
}

function AppContent() {
  const { session } = useAuth();

  if (!session) return <AuthGate />;
  return session.principalType === "owner" ? <OwnerShell /> : <WorkerShell />;
}

export default function App() {
  return (
    <AuthProvider>
      <div className="min-h-screen bg-slate-50">
        <AppContent />
      </div>
    </AuthProvider>
  );
}
