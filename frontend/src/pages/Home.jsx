/*
 * Product catalogue with search.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 */
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { productsApi } from "../api";
import ProductCard from "../components/ProductCard";
import ErrorBox from "../components/ErrorBox";

export default function Home() {
  const [params, setParams] = useSearchParams();
  const search = params.get("search") || "";
  const sort = params.get("sort") || "id";

  const [term, setTerm] = useState(search);
  const [sortField, setSortField] = useState(sort);
  const [products, setProducts] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    setError(null);
    productsApi
      .list({ search, sort })
      .then((data) => setProducts(data.products))
      .catch(setError);
  }, [search, sort]);

  const onSubmit = (e) => {
    e.preventDefault();
    setParams({ search: term, sort: sortField });
  };

  return (
    <main>
      <h1>Products</h1>
      <form className="row" onSubmit={onSubmit}>
        <input style={{ flex: 1 }} placeholder="Search products..." value={term} onChange={(e) => setTerm(e.target.value)} />
        <select value={sortField} onChange={(e) => setSortField(e.target.value)}>
          <option value="id">Newest</option>
          <option value="price">Price</option>
          <option value="name">Name</option>
        </select>
        <button>Search</button>
      </form>

      {search && (
        // [A03] DOM XSS: /?search=<img src=x onerror=alert(document.domain)>
        <p className="muted" dangerouslySetInnerHTML={{ __html: `Showing results for: <b>${search}</b>` }} />
      )}

      <ErrorBox error={error} />

      <div className="grid">
        {products.map((p) => (
          <ProductCard key={`${p.id}-${p.name}`} product={p} />
        ))}
        {!error && products.length === 0 && <p className="muted">No products found.</p>}
      </div>
    </main>
  );
}
