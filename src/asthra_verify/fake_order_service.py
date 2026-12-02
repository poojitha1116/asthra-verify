
class FakeOrderService:
    def __init__(self):
        # Fake orders stored in memory
        self.orders = {
            "ORD001": {
                "customer": "Alice",
                "amount": 1000,
                "status": "paid",
                "refunded": False
            },
            "ORD002": {
                "customer": "Bob",
                "amount": 2000,
                "status": "paid",
                "refunded": False
            }
        }

    def lookup_order(self, order_id):
        if order_id not in self.orders:
            raise ValueError(f"Order {order_id} not found")

        return self.orders[order_id]

    def request_refund(self, order_id, amount):
        order = self.lookup_order(order_id)

        if order["refunded"]:
            raise ValueError("Duplicate refund rejected")

        if amount <= 0 or amount > order["amount"]:
            raise ValueError("Invalid refund amount")

        order["refunded"] = True
        order["status"] = "refunded"

        return {
            "order_id": order_id,
            "refund_amount": amount,
            "status": "success"
        }

    def send_notification(self, order_id, message):
        self.lookup_order(order_id)

        # Simulate notification; don't send a real message
        return {
            "order_id": order_id,
            "message": message,
            "status": "simulated"
        }
