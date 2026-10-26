import axios from "axios";

// Use the same-origin Vite/Nginx API proxy by default. This also works when
// Vite chooses a fallback port because 5173 is already in use.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 15000,
});

// Attach the JWT issued by the Flask auth endpoints to every protected request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export default api;
