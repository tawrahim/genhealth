import Protected from '../../components/Protected';
import OrdersClient from '../../components/OrdersClient';

export default function OrdersPage() {
  return (
    <Protected>
      <OrdersClient />
    </Protected>
  );
}
