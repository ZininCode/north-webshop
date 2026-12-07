import { Link } from 'react-router';

export function NotFoundPage() {
  return (
    <p>
      Page not found. <Link to="/">Back to the shop</Link>
    </p>
  );
}
