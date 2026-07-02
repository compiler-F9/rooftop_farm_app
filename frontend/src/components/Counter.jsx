import React from "react";

/**
 * Large, thumb-friendly numeric stepper for field data entry.
 *
 * @param {string} label - Field label shown above the counter
 * @param {number} value - Current count
 * @param {(next: number) => void} onChange - Called with the new value
 * @param {string} [accent] - Tailwind color name driving the +/- button accents
 */
export default function Counter({ label, value, onChange, accent = "emerald" }) {
  const decrement = () => onChange(Math.max(0, value - 1));
  const increment = () => onChange(value + 1);

  const handleTextChange = (e) => {
    const raw = e.target.value.replace(/[^0-9]/g, "");
    onChange(raw === "" ? 0 : parseInt(raw, 10));
  };

  const accentClasses = {
    emerald: "bg-emerald-600 active:bg-emerald-700",
    rose: "bg-rose-600 active:bg-rose-700",
    amber: "bg-amber-600 active:bg-amber-700",
  }[accent];

  return (
    <div className="flex flex-col gap-2">
      <label className="text-sm font-medium text-slate-600">{label}</label>
      <div className="flex items-stretch gap-3">
        <button
          type="button"
          onClick={decrement}
          aria-label={`Decrease ${label}`}
          className={`w-14 h-14 shrink-0 rounded-xl text-white text-2xl font-bold shadow-sm active:scale-95 transition-transform ${accentClasses}`}
        >
          −
        </button>

        <input
          type="text"
          inputMode="numeric"
          value={value}
          onChange={handleTextChange}
          aria-label={label}
          className="flex-1 min-w-0 text-center text-3xl font-bold text-slate-800 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
        />

        <button
          type="button"
          onClick={increment}
          aria-label={`Increase ${label}`}
          className={`w-14 h-14 shrink-0 rounded-xl text-white text-2xl font-bold shadow-sm active:scale-95 transition-transform ${accentClasses}`}
        >
          +
        </button>
      </div>
    </div>
  );
}
