/*
 * Typed-ish wrappers around every /api/v1 endpoint in docs/API_CONTRACT.md.
 * Pages import from here instead of calling axios directly.
 */
import client from "./client";
import { API_BASE, ADMIN_API_KEY } from "../config";
import { getToken } from "../utils/storage";

export const authApi = {
  register: (body) => client.post("/auth/register", body),
  login: (username, password) => client.post("/auth/login", { username, password }),
  logout: () => client.post("/auth/logout"),
  forgotPassword: (email) => client.post("/auth/forgot-password", { email }),
  resetPassword: (email, code, new_password) =>
    client.post("/auth/reset-password", { email, code, new_password }),
};

export const usersApi = {
  me: () => client.get("/users/me"),
  updateMe: (body) => client.put("/users/me", body),
  list: (params = {}) => client.get("/users", { params }),
  get: (id) => client.get(`/users/${id}`),
  remove: (id) => client.delete(`/users/${id}`),
  uploadAvatar: (formData) => client.post("/users/me/avatar", formData),
};

export const walletApi = {
  transfer: (to_user_id, amount) => client.post("/wallet/transfer", { to_user_id, amount }),
};

export const productsApi = {
  // NB: params are passed through untouched - the backend concatenates them into SQL
  list: ({ search = "", sort = "id", limit } = {}) =>
    client.get("/products", { params: { search, sort, ...(limit ? { limit } : {}) } }),
  get: (id) => client.get(`/products/${id}`),
  create: (body) => client.post("/products", body),
  update: (id, body) => client.put(`/products/${id}`, body),
  addReview: (id, body) => client.post(`/products/${id}/reviews`, body),
  deleteReview: (reviewId) => client.delete(`/products/reviews/${reviewId}`),
  importImage: (url) => client.post("/products/import-image", { url }),
};

export const ordersApi = {
  create: (body) => client.post("/orders", body),
  list: (params = {}) => client.get("/orders", { params }),
  get: (id) => client.get(`/orders/${id}`),
  refund: (id) => client.post(`/orders/${id}/refund`),
  shippingQuote: (id) => client.post(`/orders/${id}/shipping-quote`),
  // [API2] Token placed in the URL (ends up in history, logs and Referer headers)
  invoiceUrl: (id, file = `invoice_${id}.txt`) =>
    `${API_BASE}/invoices/download?file=${encodeURIComponent(file)}&token=${getToken()}`,
};

export const couponsApi = {
  list: () => client.get("/coupons"),
};

export const integrationsApi = {
  getShipping: () => client.get("/integrations/shipping"),
  setShipping: (provider_url) => client.put("/integrations/shipping", { provider_url }),
};

export const miscApi = {
  greetingCard: (recipient, message) => client.post("/greeting-card", { recipient, message }),
  getCart: () => client.get("/cart"),
  saveCart: (items) => client.post("/cart", { items }),
};

export const adminApi = {
  stats: () => client.get("/admin/stats"),
  // [A02] Static key from the bundle used for the CSV export
  exportUsersUrl: () => `${API_BASE}/admin/users/export?admin_key=${ADMIN_API_KEY}`,
  ping: (host) => client.post("/admin/system/ping", { host }),
  importConfig: (yamlText) =>
    client.post("/admin/config/import", yamlText, { headers: { "Content-Type": "application/x-yaml" } }),
  resetDb: () => client.post("/admin/db/reset"),
};
