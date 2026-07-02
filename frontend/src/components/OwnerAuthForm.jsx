import React, { useState } from "react";
import { ownerLogin, ownerSignup } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function OwnerAuthForm({ onSwitchToWorker }) {
  const { login } = useAuth();
  const [mode, setMode] = useState("login"); // "login" | "signup"
  const [form, setForm] = useState({ farm_name: "", email: "", password: "" });
  const [status, setStatus] = useState({ state: "idle", message: "" });

  const update = (field) => (e) => setForm((prev) => ({ ...prev, [field]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ state: "loading", message: "" });
    try {
      const { data } =
        mode === "signup"
          ? await ownerSignup(form)
          : await ownerLogin({ email: form.email, password: form.password });
      login(data);
    } catch (err) {
      setStatus({
        state: "error",
        message: err.response?.data?.detail || "Something went wrong. Please try again.",
      });
    }
  };

  return (
    <div className="max-w-md mx-auto p-4 pt-10">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">
        {mode === "signup" ? "Create your farm account" : "Farm Owner Login"}
      </h1>
      <p className="text-sm text-slate-500 mb-6">
        {mode === "signup"
          ? "Set up your farm and get a code to share with your workers."
          : "Sign in to manage sheds, workers, and costs."}
      </p>

      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === "signup" && (
          <div>
            <label className="text-sm font-medium text-slate-600 block mb-1">Farm Name</label>
            <input
              type="text"
              required
              value={form.farm_name}
              onChange={update("farm_name")}
              placeholder="Green Valley Poultry"
              className="w-full text-base p-3 rounded-xl border border-slate-200 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>
        )}

        <div>
          <label className="text-sm font-medium text-slate-600 block mb-1">Email</label>
          <input
            type="email"
            required
            value={form.email}
            onChange={update("email")}
            placeholder="you@farm.com"
            className="w-full text-base p-3 rounded-xl border border-slate-200 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </div>

        <div>
          <label className="text-sm font-medium text-slate-600 block mb-1">Password</label>
          <input
            type="password"
            required
            minLength={8}
            value={form.password}
            onChange={update("password")}
            placeholder="At least 8 characters"
            className="w-full text-base p-3 rounded-xl border border-slate-200 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-emerald-500"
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
          className="w-full py-4 rounded-xl bg-emerald-600 text-white text-base font-semibold shadow-sm active:bg-emerald-700 disabled:opacity-60"
        >
          {status.state === "loading"
            ? "Please wait..."
            : mode === "signup"
            ? "Create Farm Account"
            : "Log In"}
        </button>
      </form>

      <button
        type="button"
        onClick={() => {
          setMode(mode === "signup" ? "login" : "signup");
          setStatus({ state: "idle", message: "" });
        }}
        className="w-full text-center text-sm text-emerald-700 font-medium mt-4"
      >
        {mode === "signup" ? "Already have an account? Log in" : "New farm? Create an account"}
      </button>

      <div className="border-t border-slate-200 my-6" />

      <button
        type="button"
        onClick={onSwitchToWorker}
        className="w-full py-3 rounded-xl border border-slate-300 text-slate-700 text-sm font-semibold"
      >
        I'm a worker — log in with a farm code
      </button>
    </div>
  );
}
