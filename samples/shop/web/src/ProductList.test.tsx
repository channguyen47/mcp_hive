import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { ProductList } from './ProductList';

afterEach(cleanup);

test('lists the products and marks those sold out', async () => {
  const load = async () => [
    { id: 1, name: 'Silk', price: 450000, stock: 3 },
    { id: 2, name: 'Scarf', price: 180000, stock: 0 },
  ];
  render(<ProductList load={load} />);
  const items = await screen.findAllByRole('listitem');
  expect(items).toHaveLength(2);
  expect(items[0].textContent).toContain('450.000');
  expect(items[1].textContent).toContain('sold out');
});

test('says when the products cannot be loaded', async () => {
  const load = async () => {
    throw new Error('No connection');
  };
  render(<ProductList load={load} />);
  expect((await screen.findByRole('alert')).textContent).toBe('No connection');
});
