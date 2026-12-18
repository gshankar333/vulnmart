/*
 * Order history.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ordersApi } from "../api";
import ErrorBox from "../components/ErrorBox";
import { money } from "../utils/prefs";

export default function Orders() {
  const [params] = useSearchParams();
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    // [A03 / API1] /orders?user_id=1 OR 1=1  is forwarded to the API (and into SQL)
    const userId = params.get("user_id");
    ordersApi
      .list(userId ? { user_id: userId } : {})
      .then(setOrders)
      .catch(setError);
  }, [params]);

  return (
    <main>
      <h1>My orders</h1>
      <ErrorBox error={error} />
      <table>
        <thead>
          <tr><th>#</th><th>Product</th><th>Qty</th><th>Total</th><th>Status</th><th>Placed</th><th /></tr>
        </thead>
        <tbody>
          {orders.map((o) => (
            <tr key={o.id}>
              <td>{o.id}</td>
              <td>{o.product_name}</td>
              <td>{o.quantity}</td>
              <td>{money(o.total)}</td>
              <td>{o.status}</td>
              <td>{o.created_at}</td>
              <td><Link to={`/orders/${o.id}`}>View</Link></td>
            </tr>
          ))}
          {!error && orders.length === 0 && (
            <tr><td colSpan={7} className="muted">No orders yet.</td></tr>
          )}
        </tbody>
      </table>
    </main>
  );
}
