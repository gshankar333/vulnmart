import { Link, useLocation } from "react-router-dom";

export default function NotFound() {
  const { pathname } = useLocation();
  return (
    <main>
      <h1>Page not found</h1>
      <p className="muted">No page at <code>{pathname}</code>.</p>
      <Link to="/">Back to the shop</Link>
    </main>
  );
}
