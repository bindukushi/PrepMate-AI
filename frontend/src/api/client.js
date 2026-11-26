import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const TOKEN_KEY = "interview_assistant_token";

export function getStoredToken() {
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token) {
  try {
    window.localStorage.setItem(TOKEN_KEY, token);
  } catch {
    // Storage can be blocked by browser settings. Login then lasts until the page is closed.
  }
}

export function clearStoredToken() {
  try {
    window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Nothing to clear.
  }
}

let unauthorizedHandler = null;

/** AuthContext registers a function here that logs the user out when the server says 401. */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

const api = axios.create({
  baseURL: API_URL,
  // A local model on a laptop CPU can be slow, so allow up to 15 minutes.
  timeout: 15 * 60 * 1000,
});

api.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url ?? "";
    const isAuthForm = url.startsWith("/auth/login") || url.startsWith("/auth/register");
    if (status === 401 && !isAuthForm) {
      clearStoredToken();
      if (unauthorizedHandler) unauthorizedHandler();
    }
    return Promise.reject(error);
  }
);

/** Turns any error into a short message that is safe to show the user. */
export function getErrorMessage(error) {
  if (axios.isAxiosError(error)) {
    if (error.response) {
      const detail = error.response.data?.detail;
      if (typeof detail === "string") return detail;
      if (Array.isArray(detail)) {
        return detail
          .map((item) => {
            const field = Array.isArray(item.loc)
              ? item.loc.filter((part) => part !== "body").join(".")
              : "";
            return field ? `${field}: ${item.msg}` : item.msg;
          })
          .join("; ");
      }
      return `The server returned an error (status ${error.response.status}).`;
    }
    if (error.code === "ECONNABORTED") {
      return "The request took too long and timed out. Try again.";
    }
    return `Cannot reach the backend at ${API_URL}. Is it running?`;
  }
  return error?.message || "Something went wrong.";
}

export const getHealth = () => api.get("/health").then((res) => res.data);
export const getRoles = () => api.get("/roles").then((res) => res.data);
export const getTopics = (role) =>
  api.get("/topics", { params: role ? { role } : {} }).then((res) => res.data);

export const register = (payload) => api.post("/auth/register", payload).then((res) => res.data);
export const login = (payload) => api.post("/auth/login", payload).then((res) => res.data);
export const getMe = () => api.get("/auth/me").then((res) => res.data);

export const generateQuestion = (payload) =>
  api.post("/generate-question", payload).then((res) => res.data);
export const evaluateAnswer = (payload) =>
  api.post("/evaluate-answer", payload).then((res) => res.data);

export const getHistory = ({ limit = 20, offset = 0 } = {}) =>
  api.get("/history", { params: { limit, offset } }).then((res) => res.data);
export const getProgress = () => api.get("/progress").then((res) => res.data);