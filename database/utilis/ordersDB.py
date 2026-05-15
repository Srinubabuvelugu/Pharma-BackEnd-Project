from database.connection import databaseConfig
from datetime import datetime


# place order
def placeOrder(data: dict, user_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)  # ✅ FIX

        customer_id = data["customerId"]
        payment_mode = data.get("paymentMode", "cash")
        items = data["items"]

        # 🔹 Step 1: Validate customer
        cursor.execute(
            "SELECT 1 FROM customers WHERE customer_id = %s AND is_active = 1",
            (customer_id,)
        )
        if not cursor.fetchone():
            return None, "CUSTOMER_NOT_FOUND"

        # 🔹 Step 2: Validate stock (LOCK rows 🔥)
        for item in items:
            cursor.execute(
                "SELECT quantity FROM inventory WHERE medicine_id = %s FOR UPDATE",
                (item["medicineId"],)
            )
            stock = cursor.fetchone()

            if not stock:
                return None, "MEDICINE_NOT_FOUND"

            if stock["quantity"] < item["quantity"]:
                return None, "INSUFFICIENT_STOCK"

        # 🔹 Step 3: Create order
        cursor.execute("""
            INSERT INTO orders (customer_id, user_id, payment_method, status, payment_status)
            VALUES (%s, %s, %s, 'confirmed', 'paid')
        """, (customer_id, user_id, payment_mode))

        order_id = cursor.lastrowid

        total_amount = 0
        order_items_response = []

        # 🔹 Step 4: Process items
        for item in items:
            medicine_id = item["medicineId"]
            qty = item["quantity"]

            # get medicine details
            cursor.execute("""
                SELECT name, sale_price 
                FROM medicines 
                WHERE medicine_id = %s
            """, (medicine_id,))
            med = cursor.fetchone()

            if not med:
                return None, "MEDICINE_NOT_FOUND"

            medicine_name = med["name"]
            price = float(med["sale_price"])

            subtotal = price * qty
            total_amount += subtotal

            # insert order item
            cursor.execute("""
                INSERT INTO order_items (order_id, medicine_id, quantity, unit_price, total_price)
                VALUES (%s, %s, %s, %s, %s)
            """, (order_id, medicine_id, qty, price, subtotal))

            # deduct stock
            cursor.execute("""
                UPDATE inventory
                SET quantity = quantity - %s
                WHERE medicine_id = %s
            """, (qty, medicine_id))

            # inventory transaction
            cursor.execute("""
                INSERT INTO inventory_transactions (
                    medicine_id, txn_type, quantity, reference_id, performed_by
                )
                VALUES (%s, 'sale', %s, %s, %s)
            """, (medicine_id, -qty, order_id, user_id))

            # build response item
            order_items_response.append({
                "medicineId": medicine_id,
                "medicineName": medicine_name,
                "quantity": qty,
                "priceAtOrder": price,
                "subtotal": subtotal
            })

        # 🔹 Step 5: Update totals
        cursor.execute("""
            UPDATE orders
            SET subtotal = %s,
                total_amount = %s
            WHERE order_id = %s
        """, (total_amount, total_amount, order_id))

        # 🔹 Step 6: Get order date
        cursor.execute(
            "SELECT order_date FROM orders WHERE order_id = %s",
            (order_id,)
        )
        order_row = cursor.fetchone()
        order_date = str(order_row["order_date"])

        db_config.commit()

        # 🔹 FINAL RESPONSE
        return {
            "orderId": order_id,
            "orderDate": order_date,
            "customerId": customer_id,
            "paymentMode": payment_mode,
            "orderTotal": total_amount,
            "items": order_items_response
        }, "success"

    except Exception as e:
        db_config.rollback()
        print(f"Order error: {e}")
        return None, "DATABASE_ERROR"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()



# get order details by order id
def getOrderDetails(order_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        query = """
        SELECT 
            o.order_id AS orderId,
            o.order_date AS orderDate,
            o.payment_method AS paymentMode,
            o.total_amount AS orderTotal,

            c.customer_id AS customerId,
            c.full_name AS customerName,
            c.phone,
            c.city,

            oi.item_id AS itemId,
            oi.quantity,
            oi.unit_price AS priceAtOrder,
            oi.total_price AS subtotal,

            m.medicine_id AS medicineId,
            m.name AS medicineName,
            m.unit AS category

        FROM orders o
        JOIN customers c ON o.customer_id = c.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN medicines m ON oi.medicine_id = m.medicine_id
        WHERE o.order_id = %s;
        """

        cursor.execute(query, (order_id,))
        rows = cursor.fetchall()

        if not rows:
            return None

        # 🔹 Build main response
        first = rows[0]

        result = {
            "orderId": first["orderId"],
            "orderDate": str(first["orderDate"]),
            "paymentMode": first["paymentMode"],
            "orderTotal": float(first["orderTotal"]),
            "customer": {
                "customerId": first["customerId"],
                "name": first["customerName"],
                "phone": first["phone"],
                "city": first["city"]
            },
            "items": []
        }

        # 🔹 Build items list
        for row in rows:
            result["items"].append({
                "itemId": row["itemId"],
                "medicine": {
                    "medicineId": row["medicineId"],
                    "name": row["medicineName"],
                    "category": row["category"]
                },
                "quantity": row["quantity"],
                "priceAtOrder": float(row["priceAtOrder"]),
                "subtotal": float(row["subtotal"])
            })

        return result

    except Exception as e:
        print(f"Error fetching order details: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get all orders for a customer
def getAllOrders(from_date=None, to_date=None, payment_mode=None, page=0, size=10):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        base_query = """
        SELECT 
            o.order_id AS orderId,
            DATE(o.order_date) AS orderDate,
            c.full_name AS customerName,
            o.total_amount AS orderTotal,
            o.payment_method AS paymentMode

        FROM orders o
        JOIN customers c ON o.customer_id = c.customer_id
        WHERE 1=1
        """

        count_query = """
        SELECT COUNT(*) AS total
        FROM orders o
        JOIN customers c ON o.customer_id = c.customer_id
        WHERE 1=1
        """

        values = []

        #  Date filter
        if from_date:
            base_query += " AND DATE(o.order_date) >= %s"
            count_query += " AND DATE(o.order_date) >= %s"
            values.append(from_date)

        if to_date:
            base_query += " AND DATE(o.order_date) <= %s"
            count_query += " AND DATE(o.order_date) <= %s"
            values.append(to_date)

        #  Payment filter
        if payment_mode:
            base_query += " AND o.payment_method = %s"
            count_query += " AND o.payment_method = %s"
            values.append(payment_mode)

        #  Sorting (latest first)
        base_query += " ORDER BY o.order_date DESC"

        #  Pagination
        offset = page * size
        base_query += " LIMIT %s OFFSET %s"
        values_with_pagination = values + [size, offset]

        #  Execute data query
        cursor.execute(base_query, tuple(values_with_pagination))
        data = cursor.fetchall()

        #  Execute count query
        cursor.execute(count_query, tuple(values))
        total = cursor.fetchone()["total"]

        return data, total

    except Exception as e:
        print(f"Error fetching orders: {e}")
        return [], 0

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

from datetime import date
# get orders by date range
def getOrdersByDateRange(from_date: str, to_date: str):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        # expand full day range
        from_dt = from_date + " 00:00:00"
        to_dt = to_date + " 23:59:59"

        # Debug (VERY IMPORTANT)
        # print("FROM:", from_dt)
        # print("TO:", to_dt)

        #  Fetch orders
        cursor.execute("""
            SELECT 
                o.order_id AS orderId,
                o.order_date AS orderDate,
                c.full_name AS customerName,
                o.total_amount AS orderTotal
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            WHERE o.order_date >= %s AND o.order_date <= %s
            ORDER BY o.order_date ASC
        """, (from_dt, to_dt))

        orders = cursor.fetchall()

        # print("ORDERS FOUND:", orders)  # 🔥 DEBUG

        #  Aggregates
        cursor.execute("""
            SELECT 
                COUNT(*) AS totalOrders,
                COALESCE(SUM(total_amount), 0) AS totalRevenue
            FROM orders
            WHERE order_date >= %s AND order_date <= %s
        """, (from_dt, to_dt))

        agg = cursor.fetchone()

        return {
            "period": {"from": from_date, "to": to_date},
            "totalOrders": agg["totalOrders"],
            "totalRevenue": float(agg["totalRevenue"]),
            "data": orders
        }

    except Exception as e:
        print(f"Error: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

# delete order by id (soft delete)
def cancelOrder(order_id: int, user_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        # Check order exists & status
        cursor.execute("""
            SELECT status 
            FROM orders 
            WHERE order_id = %s
        """, (order_id,))
        order = cursor.fetchone()

        if not order:
            return False, "ORDER_NOT_FOUND"

        if order["status"] == "cancelled":
            return False, "ORDER_ALREADY_CANCELLED"

        # Step 2: Get order items
        cursor.execute("""
            SELECT medicine_id, quantity 
            FROM order_items 
            WHERE order_id = %s
        """, (order_id,))
        items = cursor.fetchall()

        #  Restore stock
        for item in items:
            medicine_id = item["medicine_id"]
            qty = item["quantity"]

            # restore quantity
            cursor.execute("""
                UPDATE inventory
                SET quantity = quantity + %s
                WHERE medicine_id = %s
            """, (qty, medicine_id))

            # inventory transaction (stock in)
            cursor.execute("""
                INSERT INTO inventory_transactions (
                    medicine_id, txn_type, quantity, reference_id, performed_by
                )
                VALUES (%s, 'return_in', %s, %s, %s)
            """, (medicine_id, qty, order_id, user_id))

        #  Step 4: Update order status
        cursor.execute("""
            UPDATE orders
            SET status = 'cancelled',
                payment_status = 'refunded'
            WHERE order_id = %s
        """, (order_id,))

        db_config.commit()

        return True, None

    except Exception as e:
        db_config.rollback()
        print(f"Cancel order error: {e}")
        return False, "DATABASE_ERROR"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()



# get oders by payment mode
def getOrdersByPaymentMode(mode: str):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        # 🔹 Normalize mode (important)
        mode = mode.lower()

        # 🔹 Fetch orders
        cursor.execute("""
            SELECT 
                o.order_id AS orderId,
                DATE(o.order_date) AS orderDate,
                c.full_name AS customerName,
                o.total_amount AS orderTotal
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            WHERE LOWER(o.payment_method) = %s
            ORDER BY o.order_date ASC
        """, (mode,))

        orders = cursor.fetchall()

        # Aggregates
        cursor.execute("""
            SELECT 
                COUNT(*) AS totalOrders,
                COALESCE(SUM(total_amount), 0) AS totalRevenue
            FROM orders
            WHERE LOWER(payment_method) = %s
        """, (mode,))

        agg = cursor.fetchone()

        return {
            "paymentMode": mode.upper(),
            "totalOrders": agg["totalOrders"],
            "totalRevenue": float(agg["totalRevenue"]),
            "data": orders
        }

    except Exception as e:
        print(f"Error fetching orders by payment mode: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get invoice


def getInvoice(order_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        cursor.execute("""
            SELECT 
                o.order_id,
                o.order_date,
                o.payment_method,
                o.subtotal,
                o.gst_amount,
                o.total_amount,

                c.full_name,
                c.phone,
                c.city,

                oi.quantity,
                oi.unit_price,
                oi.total_price,
                m.name AS medicine_name

            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            JOIN order_items oi ON o.order_id = oi.order_id
            JOIN medicines m ON oi.medicine_id = m.medicine_id

            WHERE o.order_id = %s
              AND o.status = 'delivered'
        """, (order_id,))

        rows = cursor.fetchall()

        if not rows:
            return None

        first = rows[0]

        # Build items list
        items = []
        for row in rows:
            items.append({
                "medicineName": row["medicine_name"],
                "qty": row["quantity"],
                "unitPrice": float(row["unit_price"]),
                "total": float(row["total_price"])
            })

        # Build invoice
        invoice = {
            "invoiceNumber": f"JRP-INV-{str(order_id).zfill(5)}",
            "orderId": first["order_id"],
            "orderDate": first["order_date"].strftime("%Y-%m-%d"),
            "paymentMode": first["payment_method"].upper(),

            "billedTo": {
                "name": first["full_name"],
                "phone": first["phone"],
                "city": first["city"]
            },

            "items": items,
            "subTotal": float(first["subtotal"]),
            "gst": float(first["gst_amount"]),
            "grandTotal": float(first["total_amount"]),
            "generatedAt": datetime.now().isoformat()
        }

        return invoice

    except Exception as e:
        print(f"Error generating invoice: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()