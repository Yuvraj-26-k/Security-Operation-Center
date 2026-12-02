import axios from "axios";

let accessToken: string | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

const baseURL = import.meta.env.VITE_SOC_API_URL || "http://127.0.0.1:8000";

export function eventsSocketURL() {
  const url = new URL(baseURL, window.location.origin);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = url.pathname.replace(/\/$/, "") + "/ws/events";
  return url.toString();
}

const client = axios.create({ baseURL, timeout: 10000 });

client.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

client.interceptors.response.use(undefined, (error) => {
  if (
    accessToken &&
    error.response?.status === 401 &&
    error.config?.headers?.get("Authorization") === `Bearer ${accessToken}`
  ) {
    setAccessToken(null);
    window.dispatchEvent(new Event("soc:session-expired"));
  }
  return Promise.reject(error);
});

export default client;
