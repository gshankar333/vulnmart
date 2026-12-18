/*
 * Shared HTTP client for the VulnMart REST API.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 *
 * [A06] axios 0.21.1 has known CVEs (CVE-2021-3749 ReDoS, CVE-2023-45857 XSRF token leak).
 */
import axios from "axios";
import { API_BASE } from "../config";
import { getToken } from "../utils/storage";

const client = axios.create({
  baseURL: API_BASE,
  withCredentials: true,
});

client.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

client.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const data = error.response ? error.response.data : undefined;
    // [A09] Full server error payloads (stack traces, SQL) dumped to the browser console
    console.error("API error", data || error);
    error.data = data;
    error.status = error.response ? error.response.status : 0;
    if (data && data.error) error.message = data.error;
    return Promise.reject(error);
  }
);

export default client;
