/*
 * Route guards.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();
  const location = useLocation();
  if (!isAuthenticated) {
    const next = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }
  return children;
}

/*
 * [A01] The ONLY thing protecting the admin console UI. Bypass with DevTools:
 *   localStorage.vm_user = JSON.stringify({...JSON.parse(localStorage.vm_user), role: "admin"})
 * or via prototype pollution:  /?prefs={"__proto__":{"isAdmin":true}}
 */
export function AdminRoute({ children }) {
  const { isAuthenticated, isAdmin } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login?next=/admin" replace />;
  if (!isAdmin) {
    return (
      <main>
        <div className="flash err">Admins only.</div>
      </main>
    );
  }
  return children;
}
