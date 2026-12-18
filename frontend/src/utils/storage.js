/*
 * Session persistence.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 *
 * [A02 / A07] The JWT and the *full* user record (SSN, card number, password hash)
 * live in localStorage, where any injected script can read them.
 */
const TOKEN_KEY = "vm_token";
const USER_KEY = "vm_user";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY));
  } catch {
    return null;
  }
}

export function saveSession(token, user) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
    // [A05] Cookie without HttpOnly / Secure / SameSite
    document.cookie = `token=${token}; path=/`;
  }
  if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  document.cookie = "token=; Max-Age=0; path=/";
}
