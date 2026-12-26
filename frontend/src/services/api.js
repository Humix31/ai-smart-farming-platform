import axios from "axios";

/**
 * Resolve the backend API base URL.
 *
 * Priority:
 *  1. VITE_API_URL env var — set to the backend root WITHOUT a trailing slash
 *     and WITHOUT /api.  e.g.  http://localhost:8000
 *     Leave it EMPTY (VITE_API_URL=) for single-server Render deployments where
 *     FastAPI serves both frontend and backend on the same origin.
 *  2. Localhost fallback → only when running bare `npm run dev` with no .env.
 *  3. Production fallback → deployed Render backend.
 */
function resolveApiBaseUrl() {
  const base = import.meta.env.VITE_API_URL;

  // If VITE_API_URL is set, use it
  if (base && base.trim() !== "") {
    return base.trim().replace(/\/$/, "") + "/api";
  }

  // Local Vite development
  if (import.meta.env.DEV) {
    return "http://127.0.0.1:8000/api";
  }

  // Production Vercel deployment
  return "https://smart-crop-yield-platform-12.onrender.com/api";
}

export const API_BASE_URL = resolveApiBaseUrl();

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("smartCropToken");
  if (token && !config.skipAuth) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auth
export async function loginUser(payload) {
  const { data } = await api.post("/auth/login", payload);
  return data;
}

export async function registerUser(payload) {
  const { data } = await api.post("/auth/register", payload);
  return data;
}

export async function googleLoginUser(payload) {
  const { data } = await api.post("/auth/google", payload);
  return data;
}

export async function getCurrentUser() {
  const { data } = await api.get("/auth/me");
  return data;
}

export async function updateCurrentUser(payload) {
  const { data } = await api.patch("/auth/me", payload);
  return data;
}

export async function requestPasswordReset(payload) {
  const { data } = await api.post("/auth/password-reset/request", payload);
  return data;
}

export async function confirmPasswordReset(payload) {
  const { data } = await api.post("/auth/password-reset/confirm", payload);
  return data;
}

export async function getUsers() {
  const { data } = await api.get("/auth/users");
  return data;
}

// Admin dashboard
export async function getAdminAnalytics() {
  const { data } = await api.get("/admin/analytics");
  return data;
}

export async function getAdminUsers(params = {}) {
  const { data } = await api.get("/admin/users", { params });
  return data;
}

export async function getAdminUser(userId) {
  const { data } = await api.get(`/admin/users/${userId}`);
  return data;
}

export async function updateAdminUser(userId, payload) {
  const { data } = await api.patch(`/admin/users/${userId}`, payload);
  return data;
}

export async function exportAdminUsers(params = {}) {
  const response = await api.get("/admin/users/export", {
    params,
    responseType: "blob",
  });
  return response.data;
}

// Agricultural data and dataset administration
export async function getAgricultureDatasets(params = {}) {
  const { data } = await api.get("/agriculture/datasets", { params });
  return data;
}

export async function getAgricultureDistricts() {
  const { data } = await api.get("/agriculture/districts");
  return data;
}

export async function getAgricultureDistrictSummary(district) {
  const { data } = await api.get(
    `/agriculture/districts/${encodeURIComponent(district)}`
  );
  return data;
}

export async function getAgricultureCrops(params = {}) {
  const { data } = await api.get("/agriculture/crops", { params });
  return data;
}

export async function getAgricultureSoilRegions(params = {}) {
  const { data } = await api.get("/agriculture/soil-regions", { params });
  return data;
}

export async function getCropRecommendation(payload) {
  const { data } = await api.post("/agriculture/recommendations", payload);
  return data;
}

// Disease detection
export async function getDiseaseModelStatus() {
  const { data } = await api.get("/disease/status");
  return data;
}

export async function predictDisease(file, crop) {
  const form = new FormData();
  form.append("file", file);
  form.append("crop", crop);
  const { data } = await api.post("/disease/predict", form);
  return data;
}

export async function getDiseaseHistory() {
  const { data } = await api.get("/disease/history");
  return data;
}

export async function getAdminDatasets(params = {}) {
  const { data } = await api.get("/admin/datasets", { params });
  return data;
}

export async function previewAdminDataset(file, datasetType) {
  const form = new FormData();
  form.append("file", file);
  form.append("dataset_type", datasetType);
  const { data } = await api.post("/admin/datasets/preview", form);
  return data;
}

export async function importAdminDataset(file, metadata) {
  const form = new FormData();
  form.append("file", file);
  Object.entries(metadata).forEach(([key, value]) => {
    if (value !== null && value !== undefined && value !== "") {
      form.append(key, String(value));
    }
  });
  const { data } = await api.post("/admin/datasets/import", form);
  return data;
}

export async function getAdminDatasetHistory(params = {}) {
  const { data } = await api.get("/admin/datasets/import-history", { params });
  return data;
}

export async function getAdminDatasetDetail(datasetId) {
  const { data } = await api.get(`/admin/datasets/${datasetId}`);
  return data;
}

export async function deactivateAdminDataset(datasetId) {
  const { data } = await api.patch(`/admin/datasets/${datasetId}/deactivate`);
  return data;
}

export async function exportAdminDatasetMetadata() {
  const response = await api.get("/admin/datasets/export/metadata", {
    responseType: "blob",
  });
  return response.data;
}

// Predictions
export async function predictYield(payload) {
  const { data } = await api.post("/predictions", payload);
  return data;
}

export async function getPredictionHistory() {
  const { data } = await api.get("/predictions/history");
  return data;
}

// Weather — primary endpoint uses query params: district, taluk (optional), village (optional)
// WEATHER_API_KEY is NEVER sent from frontend; it lives only in backend/.env
export async function getWeather({ district, taluk, village } = {}) {
  if (!district) throw new Error("district is required");
  const params = new URLSearchParams({ district });
  if (taluk) params.append("taluk", taluk);
  if (village) params.append("village", village);
  const { data } = await api.get(`/weather/current?${params.toString()}`);
  return data;
}

// Legacy helper — district-only, kept for any external callers
export async function getWeatherByDistrict(district) {
  const { data } = await api.get(`/weather/${encodeURIComponent(district)}`);
  return data;
}

// Sensors / IoT
export async function getLatestSensorData(deviceId) {
  const { data } = await api.get("/sensors/latest", {
    params: deviceId ? { device_id: deviceId } : undefined,
    skipAuth: true,
  });
  return data;
}

/** @deprecated Use getLatestSensorData */
export const getSensorData = getLatestSensorData;

export async function getSensorHistory(deviceId) {
  const { data } = await api.get("/sensors/history", {
    params: deviceId ? { device_id: deviceId } : undefined,
  });
  return data;
}

export async function getSensorCalibration() {
  const { data } = await api.get("/sensors/calibration");
  return data;
}

export async function saveSensorCalibration(payload) {
  const { data } = await api.post("/sensors/calibration", payload);
  return data;
}

export async function getIoTDevices() {
  const { data } = await api.get("/iot/devices");
  return data;
}

export async function registerIoTDevice(payload) {
  const { data } = await api.post("/iot/devices/register", payload);
  return data;
}

export async function updateIoTDevice(deviceId, payload) {
  const { data } = await api.patch(
    `/iot/devices/${encodeURIComponent(deviceId)}`,
    payload
  );
  return data;
}

export async function sendPumpCommand(payload) {
  const { data } = await api.post("/iot/pump-control", payload);
  return data;
}

export async function getPumpCommandStatus(commandId) {
  const { data } = await api.get(`/iot/commands/status/${commandId}`);
  return data;
}

// Location: backend has no REST endpoints; data lives in src/data/tamilNaduLocations.js
// These wrappers exist for future backend integration
export async function getDistricts() {
  const { districts } = await import("../data/tamilNaduLocations.js");
  return districts;
}

export async function getTaluks(district) {
  const { getTaluks: _getTaluks } = await import("../data/tamilNaduLocations.js");
  return _getTaluks(district);
}

export async function getVillages(district, taluk) {
  const { getVillages: _getVillages } = await import("../data/tamilNaduLocations.js");
  return _getVillages(district, taluk);
}
