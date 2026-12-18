/*
 * Product page: buy + reviews.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { ordersApi, productsApi } from "../api";
import { useAuth } from "../context/AuthContext";
import Flash from "../components/Flash";
import { money } from "../utils/prefs";

export default function ProductDetail() {
  const { id } = useParams();
  const { isAuthenticated, refresh } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [product, setProduct] = useState(null);
  const [flash, setFlash] = useState({ message: "", ok: false });
  const [order, setOrder] = useState({ quantity: 1, coupon: "", shipping_address: "" });
  const [review, setReview] = useState({ rating: 5, comment: "" });

  const load = useCallback(() => {
    productsApi
      .get(id)
      .then((p) => {
        setProduct(p);
        document.title = `VulnMart - ${p.name}`;
      })
      .catch((e) => setFlash({ message: e.message }));
  }, [id]);

  useEffect(load, [load]);

  const requireLogin = () => {
    if (isAuthenticated) return false;
    navigate(`/login?next=${encodeURIComponent(location.pathname)}`);
    return true;
  };

  const placeOrder = async (e) => {
    e.preventDefault();
    if (requireLogin()) return;
    try {
      const o = await ordersApi.create({
        product_id: Number(id),
        quantity: Number(order.quantity), // [API6] negative values are accepted by the API
        unit_price: product.price, // [API3] client-supplied price is trusted by the API
        coupon: order.coupon || undefined,
        shipping_address: order.shipping_address,
      });
      await refresh();
      setFlash({ message: `Order #${o.id} placed. Total charged: ${money(o.total)}`, ok: true });
    } catch (err) {
      setFlash({ message: err.message });
    }
  };

  const postReview = async (e) => {
    e.preventDefault();
    if (requireLogin()) return;
    try {
      await productsApi.addReview(id, { rating: Number(review.rating), comment: review.comment });
      setReview({ rating: 5, comment: "" });
      load();
    } catch (err) {
      setFlash({ message: err.message });
    }
  };

  if (!product) return <main><Flash {...flash} /></main>;

  return (
    <main>
      <Flash {...flash} />
      <div className="two">
        <div className="card">
          <img src={product.image_url || "/img/box.svg"} alt="" />
          <h1>{product.name}</h1>
          <p dangerouslySetInnerHTML={{ __html: product.description || "" }} />
          <p className="price">{money(product.price)}</p>
          <p className="muted">{product.stock} in stock</p>
        </div>
        <div className="card">
          <h2>Buy</h2>
          <form className="stack" onSubmit={placeOrder}>
            <label>
              Quantity{" "}
              <input type="number" value={order.quantity} onChange={(e) => setOrder({ ...order, quantity: e.target.value })} />
            </label>
            <label>
              Coupon{" "}
              <input placeholder="e.g. WELCOME10" value={order.coupon} onChange={(e) => setOrder({ ...order, coupon: e.target.value })} />
            </label>
            <label>
              Shipping address{" "}
              <input placeholder="Street, City" value={order.shipping_address}
                onChange={(e) => setOrder({ ...order, shipping_address: e.target.value })} />
            </label>
            <button>Place order</button>
          </form>
        </div>
      </div>

      <h2>Reviews</h2>
      <div className="card">
        {product.reviews.length === 0 && <p className="muted">No reviews yet.</p>}
        {product.reviews.map((r) => (
          <div className="review" key={r.id}>
            <b>{r.username}</b> · {"★".repeat(r.rating || 0)}
            {/* [A03] Stored XSS - review HTML rendered verbatim */}
            <div dangerouslySetInnerHTML={{ __html: r.comment }} />
            <span className="muted">{r.created_at}</span>
          </div>
        ))}

        <form className="stack" style={{ marginTop: 12 }} onSubmit={postReview}>
          <select value={review.rating} onChange={(e) => setReview({ ...review, rating: e.target.value })}>
            {[5, 4, 3, 2, 1].map((n) => <option key={n}>{n}</option>)}
          </select>
          <textarea rows={3} placeholder="Write a review (HTML allowed!)" value={review.comment}
            onChange={(e) => setReview({ ...review, comment: e.target.value })} />
          <button>Post review</button>
        </form>
      </div>
    </main>
  );
}
