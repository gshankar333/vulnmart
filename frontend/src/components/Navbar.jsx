import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { money } from "../utils/prefs";

export default function Navbar() {
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const navigate = useNavigate();

  const onLogout = async (e) => {
    e.preventDefault();
    await logout();
    navigate("/");
  };

  return (
    <>
      <nav>
        <Link className="brand" to="/">🛒 VulnMart</Link>
        <Link to="/">Shop</Link>
        {isAuthenticated && <Link to="/orders">My Orders</Link>}
        {isAuthenticated && <Link to="/profile">Profile</Link>}
        {isAdmin && <Link to="/admin">Admin</Link>}
        <span className="spacer" />
        {isAuthenticated && user ? (
          <>
            <span className="who">Hi, {user.username} · {money(user.balance)}</span>
            <a href="#" onClick={onLogout}>Logout</a>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/register">Register</Link>
          </>
        )}
      </nav>
      <div className="banner">
        ⚠ VulnMart is deliberately vulnerable software for security training. Do not enter real data.
      </div>
    </>
  );
}
