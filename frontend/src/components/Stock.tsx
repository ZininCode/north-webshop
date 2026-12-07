export function Stock({ stock }: { stock: number }) {
  return (
    <p className={stock === 0 ? 'stock sold-out' : 'stock'}>
      {stock > 0 ? `${stock} in stock` : 'Currently out of stock'}
    </p>
  );
}
