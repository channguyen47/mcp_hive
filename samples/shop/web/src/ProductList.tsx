import { useEffect, useState } from 'react';
import type { Product } from './api';

const price = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' });

export function ProductList({ load }: { load: () => Promise<Product[]> }) {
  const [products, setProducts] = useState<Product[]>();
  const [error, setError] = useState<string>();

  useEffect(() => {
    load().then(setProducts, (e: Error) => setError(e.message));
  }, [load]);

  if (error) {
    return <p role="alert">{error}</p>;
  }
  if (!products) {
    return <p>Loading…</p>;
  }
  return (
    <ul>
      {products.map((product) => (
        <li key={product.id}>
          {product.name}: {price.format(product.price)}
          {product.stock === 0 && ' (sold out)'}
        </li>
      ))}
    </ul>
  );
}
