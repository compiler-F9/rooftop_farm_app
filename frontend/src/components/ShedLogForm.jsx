import React, { useEffect, useState } from "react";
import Counter from "./Counter";
import { getSheds, saveShedLog } from "../api/client";

const emptyCounts = { eggs_collected: 0, damaged_eggs: 0, mortality_count: 0 };

const todayISO = () => new Date().toISOString().split("T")[0];

export default function ShedLogForm() {
  const [sheds, setSheds] = useState([]);
  const [shedsLoading, setShedsLoading] = useState(true);
  const [activeShedId, setActiveShedId] = useState(null);
  const [logDate, setLogDate] = useState(todayISO());
  const [countsByShed, setCountsByShed] = useState({});
  const [status, setStatus] = useState({ state: "idle", message: "" });

  // Sheds are fetched per logged-in principal: owner sees all sheds,
  // a worker only sees the sheds they're assigned to.
  useEffect(() => {
    (async () => {
      try {
        const { data } = await getSheds();
        setSheds(data);
        setCountsByShed(Object.fromEntries(data.map((s) => [s.id, { ...emptyCounts }])));
        if (data.length > 0) setActiveShedId(data[0].id);
      } catch {
        setStatus({ state: "error", message: "Could not load sheds." });
      } finally {
        setShedsLoading(false);
      }
    })();
  }, []);

  const activeShed = sheds.find((s) => s.id === activeShedId);
  const activeCounts = activeShedId ? countsByShed[activeShedId] : null;

  const updateCount = (field, value) => {
    setCountsByShed((prev) => ({
      ...prev,
      [activeShedId]: { ...prev[activeShedId], [field]: value },
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ state: "loading", message: "" });

    try {
      await saveShedLog({
        shed_id: activeShedId,
        log_date: logDate,
        ...activeCounts,
      });
      setStatus({
        state: "success",
        message: `${activeShed.name} log saved for ${logDate}.`,
      });
      setCountsByShed((prev) => ({ ...prev, [activeShedId]: { ...emptyCounts } }));
    } catch (err) {
      setStatus({
        state: "error",
        message:
          err.response?.data?.detail || "Could not save the log. Please try again.",
      });
    }
  };

  if (shedsLoading) {
    return <p className="text-center text-slate-500 p-8">Loading sheds...</p>;
  }

  if (sheds.length === 0) {
    return (
      <p className="text-center text-slate-500 p-8">
        No sheds assigned to you yet. Ask the farm owner to assign you a shed.
      </p>
    );
  }

  return (
    <div className="max-w-md mx-auto p-4 pb-10">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Daily Shed Log</h1>
      <p className="text-sm text-slate-500 mb-5">
        Record today's collection, damage, and mortality per shed.
      </p>

      {/* Tab bar */}
      <div className="flex bg-slate-100 rounded-xl p-1 mb-5 overflow-x-auto" role="tablist">
        {sheds.map((shed) => (
          <button
            key={shed.id}
            role="tab"
            aria-selected={activeShedId === shed.id}
            onClick={() => {
              setActiveShedId(shed.id);
              setStatus({ state: "idle", message: "" });
            }}
            className={`flex-1 py-2.5 rounded-lg text-sm font-semibold transition-colors whitespace-nowrap px-3 ${
              activeShedId === shed.id
                ? "bg-white text-emerald-700 shadow-sm"
                : "text-slate-500"
            }`}
          >
            {shed.name}
          </button>
        ))}
      </div>

      {activeCounts && (
        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="text-sm font-medium text-slate-600 block mb-1">
              Log Date
            </label>
            <input
              type="date"
              value={logDate}
              onChange={(e) => setLogDate(e.target.value)}
              max={todayISO()}
              required
              className="w-full text-base p-3 rounded-xl border border-slate-200 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-4 space-y-5 shadow-sm">
            <Counter
              label="Eggs Collected"
              value={activeCounts.eggs_collected}
              onChange={(v) => updateCount("eggs_collected", v)}
              accent="emerald"
            />
            <Counter
              label="Damaged Eggs"
              value={activeCounts.damaged_eggs}
              onChange={(v) => updateCount("damaged_eggs", v)}
              accent="amber"
            />
            <Counter
              label="Mortality Count"
              value={activeCounts.mortality_count}
              onChange={(v) => updateCount("mortality_count", v)}
              accent="rose"
            />
          </div>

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

          <button
            type="submit"
            disabled={status.state === "loading"}
            className="w-full py-4 rounded-xl bg-emerald-600 text-white text-base font-semibold shadow-sm active:bg-emerald-700 active:scale-[0.99] transition-transform disabled:opacity-60"
          >
            {status.state === "loading" ? "Saving..." : `Save ${activeShed.name} Log`}
          </button>
        </form>
      )}
    </div>
  );
}
