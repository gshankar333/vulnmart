import { Link } from "react-router-dom";
import { money } from "../utils/prefs";

export default function ProductCard({ product }) {
  return (
    <div className="card">
      <img src={product.image_url || "/img/box.svg"} alt="" />
      <h3>
        <Link to={`/products/${product.id}`}>{product.name}</Link>
      </h3>
      {/* [A03] Description rendered as HTML - UNION-based SQLi output or admin-edited text lands here */}
      <p className="muted" dangerouslySetInnerHTML={{ __html: product.description || "" }} />
      <p className="price">{money(product.price)}</p>
    </div>
  );
}
