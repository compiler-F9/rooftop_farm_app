import React, { useState } from "react";
import { listWorkersForFarmCode, workerLogin } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function WorkerLoginForm({ onSwitchToOwner }) {
  const { login } = useAuth();
  const [step, setStep] = useState("farm-code"); // "farm-code" | "pick-worker" | "pin"
  const [farmCode, setFarmCode] = useState("");
  const [workers, setWorkers] = useState([]);
  const [selectedWorker, setSelectedWorker] = useState(null);
  const [pin, setPin] = useState("");
  const [status, setStatus] = useState({ state: "idle", message: "" });

  const handleFindFarm = async (e) => {
    e.preventDefault();
    setStatus({ state: "loading", message: "" });
    try {
      const { data } = await listWorkersForFarmCode(farmCode.trim().toUpperCase());
      if (data.length === 0) {
        setStatus({ state: "error", message: "No active workers found for this farm code." });
        return;
      }
      setWorkers(data);
      setStep("pick-worker");
      setStatus({ state: "idle", message: "" });
    } catch (err) {
      setStatus({
        state: "error",
        message: err.response?.data?.detail || "Farm code not recognized.",
      });
    }
  };

  const handlePinSubmit = async (e) => {
    e.preventDefault();
    setStatus({ state: "loading", message: "" });
    try {
      const { data } = await workerLogin({
        farm_code: farmCode.trim().toUpperCase(),
        worker_id: selectedWorker.id,
        pin,
      });
      login(data);
    } catch (err) {
      setStatus({
        state: "error",
        message: err.response?.data?.detail || "Invalid PIN. Please try again.",
      });
      setPin("");
    }
  };

  return (
    <div className="max-w-md mx-auto p-4 pt-10">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Worker Login</h1>
      <p className="text-sm text-slate-500 mb-6">
        Enter the farm code your owner gave you to get started.
      </p>

      {step === "farm-code" && (
        <form onSubmit={handleFindFarm} className="space-y-4">
          <div>
            <label className="text-sm font-medium text-slate-600 block mb-1">Farm Code</label>
            <input
              type="text"
              required
              value={farmCode}
              onChange={(e) => setFarmCode(e.target.value)}
              placeholder="e.g. A1B2C3"
              className="w-full text-base p-3 rounded-xl border border-slate-200 bg-slate-50 uppercase tracking-widest focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>

          {status.state === "error" && (
            <p className="text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded-lg p-3">
              {status.message}
            </p>
          )}

          <button
            type="submit"
            disabled={status.state === "loading"}
            className="w-full py-4 rounded-xl bg-emerald-600 text-white text-base font-semibold shadow-sm disabled:opacity-60"
          >
            {status.state === "loading" ? "Looking up farm..." : "Continue"}
          </button>
        </form>
      )}

      {step === "pick-worker" && (
        <div className="space-y-3">
          <p className="text-sm font-medium text-slate-600 mb-2">Who are you?</p>
          {workers.map((worker) => (
            <button
              key={worker.id}
              onClick={() => {
                setSelectedWorker(worker);
                setStep("pin");
                setStatus({ state: "idle", message: "" });
              }}
              className="w-full text-left p-4 rounded-xl border border-slate-200 bg-white font-semibold text-slate-800 active:bg-slate-50"
            >
              {worker.name}
            </button>
          ))}
          <button
            type="button"
            onClick={() => setStep("farm-code")}
            className="w-full text-center text-sm text-slate-500 mt-2"
          >
            ← Use a different farm code
          </button>
        </div>
      )}

      {step === "pin" && (
        <form onSubmit={handlePinSubmit} className="space-y-4">
          <p className="text-sm font-medium text-slate-600">
            Enter PIN for <span className="font-bold text-slate-800">{selectedWorker.name}</span>
          </p>
          <input
            type="password"
            inputMode="numeric"
            required
            autoFocus
            maxLength={6}
            value={pin}
            onChange={(e) => setPin(e.target.value.replace(/[^0-9]/g, ""))}
            placeholder="••••"
            className="w-full text-center text-3xl tracking-[0.5em] p-4 rounded-xl border border-slate-200 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />

          {status.state === "error" && (
            <p className="text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded-lg p-3">
              {status.message}
            </p>
          )}

          <button
            type="submit"
            disabled={status.state === "loading"}
            className="w-full py-4 rounded-xl bg-emerald-600 text-white text-base font-semibold shadow-sm disabled:opacity-60"
          >
            {status.state === "loading" ? "Logging in..." : "Log In"}
          </button>
          <button
            type="button"
            onClick={() => setStep("pick-worker")}
            className="w-full text-center text-sm text-slate-500"
          >
            ← Not you?
          </button>
        </form>
      )}

      <div className="border-t border-slate-200 my-6" />

      <button
        type="button"
        onClick={onSwitchToOwner}
        className="w-full py-3 rounded-xl border border-slate-300 text-slate-700 text-sm font-semibold"
      >
        I'm the farm owner
      </button>
    </div>
  );
}
