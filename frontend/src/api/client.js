import axios from "axios";

const API_BASE_URL = import.meta.env?.VITE_API_BASE_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
});

const TOKEN_STORAGE_KEY = "poultry_auth_token";

export const getStoredToken = () => localStorage.getItem(TOKEN_STORAGE_KEY);
export const setStoredToken = (token) => localStorage.setItem(TOKEN_STORAGE_KEY, token);
export const clearStoredToken = () => localStorage.removeItem(TOKEN_STORAGE_KEY);

// Attach the bearer token to every request automatically.
api.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// --- Auth ---------------------------------------------------------------

export const ownerSignup = (payload) => api.post("/auth/owner/signup", payload);
export const ownerLogin = (payload) => api.post("/auth/owner/login", payload);
export const workerLogin = (payload) => api.post("/auth/worker/login", payload);
export const listWorkersForFarmCode = (farmCode) =>
  api.get(`/workers/public/${farmCode}`);

// --- Sheds ----------------------------------------------------------------

export const getSheds = () => api.get("/sheds");

// --- Shed logs --------------------------------------------------------------

export const saveShedLog = (payload) => api.post("/shed-logs", payload);
export const getShedLogs = (params) => api.get("/shed-logs", { params });

// --- Feed purchases ---------------------------------------------------------

export const createFeedPurchase = (payload) => api.post("/feed-purchases", payload);
export const getFeedPurchases = (params) => api.get("/feed-purchases", { params });

// --- Analytics --------------------------------------------------------------

export const getCostPerEgg = (startDate, endDate) =>
  api.get("/analytics/cost-per-egg", {
    params: { start_date: startDate, end_date: endDate },
  });

// --- Workers (owner management) ---------------------------------------------

export const listWorkers = () => api.get("/workers");
export const createWorker = (payload) => api.post("/workers", payload);
export const updateWorkerSheds = (workerId, shedIds) =>
  api.put(`/workers/${workerId}/sheds`, { shed_ids: shedIds });
export const deactivateWorker = (workerId) => api.delete(`/workers/${workerId}`);

export default api;
