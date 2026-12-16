
from django.db import connection, transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .customer_auth import get_customer


class CancellationError(Exception):
    pass


@api_view(["POST"])
@permission_classes([AllowAny])
def cancel_order_api(request, order_id):

    customer = get_customer(request)

    if customer is None:
        return Response(
            {"error": "Authentication required."},
            status=401
        )

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:

                cursor.execute("""
                    SELECT order_status, payment_status
                    FROM orders
                    WHERE order_id = %s
                    AND customer_id = %s
                    FOR UPDATE
                """, [order_id, customer.customer_id])

                order = cursor.fetchone()

                if not order:
                    return Response(
                        {"error": "Order not found."},
                        status=404
                    )

                order_status, payment_status = order

                if order_status not in (
                    "Pending",
                    "Confirmed",
                    "Processing",
                    "Packed"
                ):
                    raise CancellationError(
                        "This order cannot be cancelled."
                    )

                cursor.execute("""
                    SELECT shipment_id, shipment_status
                    FROM shipments
                    WHERE order_id = %s
                    FOR UPDATE
                """, [order_id])

                shipments = cursor.fetchall()

                for shipment_id, shipment_status in shipments:
                    if shipment_status not in (
                        "Pending", "Packed"
                    ):
                        raise CancellationError(
                            "Shipment can no longer be cancelled."
                        )

                if payment_status not in ("Paid", "Pending"):
                    raise CancellationError(
                        "Payment status requires manual review."
                    )

                cursor.execute("""
                    SELECT variant_id, quantity
                    FROM order_items
                    WHERE order_id = %s
                    ORDER BY variant_id
                """, [order_id])

                items = cursor.fetchall()

                for variant_id, quantity in items:
                    cursor.execute("""
                        UPDATE product_variants
                        SET stock_quantity =
                            stock_quantity + %s
                        WHERE variant_id = %s
                    """, [quantity, variant_id])

                    if cursor.rowcount != 1:
                        raise CancellationError(
                            "Inventory restoration failed."
                        )

                new_payment_status = (
                    "Refunded"
                    if payment_status == "Paid"
                    else "Failed"
                )

                cursor.execute("""
                    UPDATE orders
                    SET order_status = 'Cancelled',
                        payment_status = %s
                    WHERE order_id = %s
                """, [new_payment_status, order_id])

                cursor.execute("""
                    UPDATE payments
                    SET payment_status = 'Refunded'
                    WHERE order_id = %s
                    AND payment_status = 'Success'
                    AND is_simulated = 1
                """, [order_id])

                cursor.execute("""
                    UPDATE payments
                    SET payment_status = 'Failed'
                    WHERE order_id = %s
                    AND payment_status = 'Pending'
                    AND is_simulated = 1
                """, [order_id])

                cursor.execute("""
                    UPDATE shipments
                    SET shipment_status = 'Cancelled'
                    WHERE order_id = %s
                """, [order_id])

                for shipment_id, shipment_status in shipments:
                    cursor.execute("""
                        INSERT INTO shipment_updates
                        (
                            shipment_id,
                            tracking_status,
                            description
                        )
                        VALUES (
                            %s,
                            'Cancelled',
                            'Order cancelled by customer.'
                        )
                    """, [shipment_id])

        return Response({
            "message": "Order cancelled successfully.",
            "order_id": order_id,
            "order_status": "Cancelled",
            "payment_status": new_payment_status
        })

    except CancellationError as error:
        return Response(
            {"error": str(error)},
            status=400
        )
