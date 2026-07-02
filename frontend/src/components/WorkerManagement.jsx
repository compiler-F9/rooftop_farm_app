import React, { useCallback, useEffect, useState } from "react";
import {
  createWorker,
  deactivateWorker,
  getSheds,
  listWorkers,
  updateWorkerSheds,
} from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function WorkerManagement() {
  const { session } = useAuth();
  const [sheds, setSheds] = useState([]);
  const [workers, setWorkers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ name: "", pin: "", shed_ids: [] });
  const [status, setStatus] = useState({ state: "idle", message: "" });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [shedsRes, workersRes] = await Promise.all([getSheds(), listWorkers()]);
      setSheds(shedsRes.data);
      setWorkers(workersRes.data);
    } catch {
      setStatus({ state: "error", message: "Could not load workers or sheds." });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const toggleFormShed = (shedId) => {
    setForm((prev) => ({
      ...prev,
      shed_ids: prev.shed_ids.includes(shedId)
        ? prev.shed_ids.filter((id) => id !== shedId)
        : [...prev.shed_ids, shedId],
    }));
  };

  const handleCreateWorker = async (e) => {
    e.preventDefault();
    setStatus({ state: "loading", message: "" });
    try {
      await createWorker(form);
      setForm({ name: "", pin: "", shed_ids: [] });
      setStatus({ state: "success", message: `${form.name} added.` });
      loadData();
    } catch (err) {
      setStatus({
        state: "error",
        message: err.response?.data?.detail || "Could not add worker.",
      });
    }
  };

  const toggleWorkerShed = async (worker, shedId) => {
    const nextShedIds = worker.assigned_shed_ids.includes(shedId)
      ? worker.assigned_shed_ids.filter((id) => id !== shedId)
      : [...worker.assigned_shed_ids, shedId];
    try {
      await updateWorkerSheds(worker.id, nextShedIds);
      loadData();
    } catch {
      setStatus({ state: "error", message: "Could not update shed assignment." });
    }
  };

  const handleDeactivate = async (worker) => {
    try {
      await deactivateWorker(worker.id);
      loadData();
    } catch {
      setStatus({ state: "error", message: "Could not remove worker." });
    }
  };

  if (loading) {
    return <p className="text-center text-slate-500 p-8">Loading...</p>;
  }

  return (
    <div className="max-w-md mx-auto p-4 pb-10 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-800 mb-1">Workers</h1>
        <p className="text-sm text-slate-500">
          Share farm code <span className="font-mono font-bold text-slate-700">{session.farmCode}</span>{" "}
          with your workers so they can log in.
        </p>
      </div>

      {/* Add worker */}
      <form
        onSubmit={handleCreateWorker}
        className="bg-white rounded-2xl border border-slate-200 p-4 space-y-4 shadow-sm"
      >
        <h2 className="font-semibold text-slate-700">Add a worker</h2>
        <input
          type="text"
          required
          placeholder="Worker name"
          value={form.name}
          onChange={(e) => setForm((prev) => ({ ...prev, name: e.target.value }))}
          className="w-full text-base p-3 rounded-xl border border-slate-200 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-emerald-500"
        />
        <input
          type="password"
          required
          inputMode="numeric"
          minLength={4}
          maxLength={6}
          placeholder="4-6 digit PIN"
          value={form.pin}
          onChange={(e) =>
            setForm((prev) => ({ ...prev, pin: e.target.value.replace(/[^0-9]/g, "") }))
          }
          className="w-full text-base p-3 rounded-xl border border-slate-200 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-emerald-500"
        />

        <div>
          <p className="text-sm font-medium text-slate-600 mb-2">Assign sheds</p>
          <div className="flex flex-wrap gap-2">
            {sheds.map((shed) => (
              <button
                type="button"
                key={shed.id}
                onClick={() => toggleFormShed(shed.id)}
                className={`px-4 py-2 rounded-lg text-sm font-semibold border ${
                  form.shed_ids.includes(shed.id)
                    ? "bg-emerald-600 text-white border-emerald-600"
                    : "bg-white text-slate-600 border-slate-300"
                }`}
              >
                {shed.name}
              </button>
            ))}
          </div>
        </div>

        <button
          type="submit"
          disabled={status.state === "loading"}
          className="w-full py-3 rounded-xl bg-emerald-600 text-white font-semibold disabled:opacity-60"
        >
          Add Worker
        </button>
      </form>

      {status.state === "error" && (
        <p className="text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded-lg p-3">
          {status.message}
        </p>
      )}
      {status.state === "success" && (
        <p className="text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-3">
          {status.message}
        </p>
      )}

      {/* Worker list */}
      <div className="space-y-3">
        <h2 className="font-semibold text-slate-700">Current workers</h2>
        {workers.length === 0 && (
          <p className="text-sm text-slate-500">No workers added yet.</p>
        )}
        {workers.map((worker) => (
          <div
            key={worker.id}
            className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <p className="font-semibold text-slate-800">{worker.name}</p>
              <button
                onClick={() => handleDeactivate(worker)}
                className="text-xs font-semibold text-rose-600"
              >
                Remove
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {sheds.map((shed) => (
                <button
                  key={shed.id}
                  onClick={() => toggleWorkerShed(worker, shed.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${
                    worker.assigned_shed_ids.includes(shed.id)
                      ? "bg-emerald-600 text-white border-emerald-600"
                      : "bg-white text-slate-500 border-slate-300"
                  }`}
                >
                  {shed.name}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
