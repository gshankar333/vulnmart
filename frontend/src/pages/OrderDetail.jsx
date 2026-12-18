/*
 * Order details: shipping quote, refund, invoice.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { ordersApi } from "../api";
import { useAuth } from "../context/AuthContext";
import Flash from "../components/Flash";
import ErrorBox from "../components/ErrorBox";
import { money } from "../utils/prefs";

export default function OrderDetail() {
  // [API1] Change the id in the URL (/orders/3) to view other customers' orders
  const { id } = useParams();
  const { refresh } = useAuth();
  const [order, setOrder] = useState(null);
  const [flash, setFlash] = useState({ message: "", ok: false });
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    ordersApi.get(id).then(setOrder).catch((e) => setFlash({ message: e.message }));
  }, [id]);

  useEffect(load, [load]);

  const quote = async () => {
    setError(null);
    try {
      await ordersApi.shippingQuote(id);
      load();
    } catch (e) {
      setError(e);
    }
  };

  const refund = async () => {
    try {
      // [API6] Can be repeated; refund is credited to the caller
      const r = await ordersApi.refund(id);
      setFlash({ message: `Refunded ${money(r.amount)}`, ok: true });
      await refresh();
      load();
    } catch (e) {
      setFlash({ message: e.message });
    }
  };

  if (!order) return <main><Flash {...flash} /></main>;

  return (
    <main>
      <Flash {...flash} />
      <ErrorBox error={error} />
      <div className="card">
        <h1>Order #{order.id}</h1>
        <p>
          <b>{order.product_name}</b> × {order.quantity} — {money(order.total)}{" "}
          {order.coupon && `(coupon ${order.coupon})`}
        </p>
        <p>Customer: {order.username} &lt;{order.email}&gt; · {order.phone}</p>
        <p>Ship to: {order.shipping_address || "-"}</p>
        <p>Status: <b>{order.status}</b> · ETA: {order.shipping_eta || "n/a"}</p>
      </div>
      <div className="row" style={{ marginTop: 12 }}>
        <button onClick={quote}>Get shipping quote</button>
        <button className="secondary" onClick={refund}>Request refund</button>
        {/* [A01 / API2] Token in URL; `file` parameter is traversable on the backend */}
        <a className="btn" href={ordersApi.invoiceUrl(order.id)} target="_blank" rel="noreferrer">Download invoice</a>
      </div>

      <h2>Carrier note</h2>
      {/* [API10 / A03] HTML supplied by the third-party carrier rendered verbatim */}
      <div className="card" dangerouslySetInnerHTML={{ __html: order.carrier_note || "<span class='muted'>No quote yet.</span>" }} />
    </main>
  );
}
