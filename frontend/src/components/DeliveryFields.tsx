import type { Customer } from '../api/types';

export function DeliveryFields({ customer }: { customer?: Customer }) {
  return (
    <>
      <label>
        Recipient
        <input
          name="recipient"
          required
          maxLength={120}
          defaultValue={customer?.recipient ?? ''}
          autoComplete="shipping name"
        />
      </label>
      <label>
        Delivery address
        <textarea
          name="address"
          required
          maxLength={500}
          defaultValue={customer?.address ?? ''}
          autoComplete="shipping street-address"
        />
      </label>
    </>
  );
}
