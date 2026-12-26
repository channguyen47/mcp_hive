import { createRoot } from 'react-dom/client';
import { fetchProducts } from './api';
import { ProductList } from './ProductList';

createRoot(document.getElementById('root')!).render(<ProductList load={fetchProducts} />);
