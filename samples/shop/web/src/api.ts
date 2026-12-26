export interface Product {
  id: number;
  name: string;
  price: number;
  stock: number;
}

export async function fetchProducts(): Promise<Product[]> {
  const answer = await fetch('/api/products');
  if (!answer.ok) {
    throw new Error(`The products could not be loaded (${answer.status})`);
  }
  return answer.json();
}
