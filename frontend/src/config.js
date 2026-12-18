/*
 * Frontend configuration (values come from frontend/.env at build time).
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
export const API_BASE = import.meta.env.VITE_API_BASE || "/api/v1";

// [A02 / API2] Static admin key compiled into the public bundle.
//              Grants GET /api/v1/admin/users/export?admin_key=...
export const ADMIN_API_KEY = import.meta.env.VITE_ADMIN_API_KEY;

// [API9] Legacy & internal endpoints still referenced. TODO: remove before go-live.
export const LEGACY_API = import.meta.env.VITE_LEGACY_API;
export const INTERNAL_HEALTH = import.meta.env.VITE_INTERNAL_HEALTH;
export const DEBUG_ENDPOINT = import.meta.env.VITE_DEBUG_ENDPOINT;
