from datetime import datetime
from database.connection import databaseConfig
def getRevenueReport(from_date: str, to_date: str):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        # 🔹 Convert to datetime (full day range)
        from_dt = f"{from_date} 00:00:00"
        to_dt = f"{to_date} 23:59:59"

        cursor.execute("""
            SELECT 
                COUNT(*) AS totalOrders,
                COALESCE(SUM(total_amount), 0) AS totalRevenue,
                COALESCE(AVG(total_amount), 0) AS averageOrderValue
            FROM orders
            WHERE status = 'delivered'
              AND order_date BETWEEN %s AND %s
        """, (from_dt, to_dt))

        result = cursor.fetchone()

        # Handle no data
        if result["totalOrders"] == 0:
            return {
                "period": {"from": from_date, "to": to_date},
                "totalOrders": 0,
                "totalRevenue": 0.0,
                "averageOrderValue": 0.0
            }

        return {
            "period": {
                "from": from_date,
                "to": to_date
            },
            "totalOrders": result["totalOrders"],
            "totalRevenue": float(result["totalRevenue"]),
            "averageOrderValue": round(float(result["averageOrderValue"]), 2)
        }

    except Exception as e:
        print(f"Error fetching revenue report: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get revenue report by payment mode
def getRevenueByPaymentMode():
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        # Payment mode wise aggregation
        cursor.execute("""
            SELECT 
                o.payment_method AS paymentMode,
                COUNT(*) AS totalOrders,
                COALESCE(SUM(o.total_amount), 0) AS totalRevenue,
                COALESCE(AVG(o.total_amount), 0) AS avgOrderValue
            FROM orders o
            WHERE o.status = 'delivered'
            GROUP BY o.payment_method
            ORDER BY totalRevenue DESC
        """)

        data = cursor.fetchall()

        # Grand total
        cursor.execute("""
            SELECT COALESCE(SUM(total_amount), 0) AS grandTotal
            FROM orders
            WHERE status = 'delivered'
        """)

        grand_total = cursor.fetchone()["grandTotal"]

        # Format values
        for item in data:
            item["paymentMode"] = item["paymentMode"].upper()
            item["totalRevenue"] = float(item["totalRevenue"])
            item["avgOrderValue"] = round(float(item["avgOrderValue"]), 2)

        return {
            "data": data,
            "grandTotal": float(grand_total)
        }

    except Exception as e:
        print(f"Error fetching revenue by payment mode: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# best selling medicines report

def getBestSellingMedicines(limit: int = 5, from_date: str = None, to_date: str = None):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        # 🔹 Default full range if not provided
        from_dt = f"{from_date} 00:00:00" if from_date else "2000-01-01 00:00:00"
        to_dt = f"{to_date} 23:59:59" if to_date else "2100-12-31 23:59:59"

        cursor.execute("""
            SELECT 
                m.medicine_id AS medicineId,
                m.name,
                m.unit AS category,

                SUM(oi.quantity) AS totalQuantitySold,
                SUM(oi.total_price) AS totalRevenue

            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            JOIN medicines m ON oi.medicine_id = m.medicine_id

            WHERE o.status = 'delivered'
              AND o.order_date BETWEEN %s AND %s

            GROUP BY m.medicine_id, m.name, m.unit

            ORDER BY totalQuantitySold DESC

            LIMIT %s
        """, (from_dt, to_dt, limit))

        data = cursor.fetchall()

        # 🔹 Format values
        for item in data:
            item["totalQuantitySold"] = int(item["totalQuantitySold"])
            item["totalRevenue"] = float(item["totalRevenue"])

        return data

    except Exception as e:
        print(f"Error fetching best sellers: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# top customers report (by total spending)
def getTopCustomer():
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        cursor.execute("""
            SELECT 
                c.customer_id AS customerId,
                c.full_name AS name,
                c.phone,
                c.city,

                COUNT(o.order_id) AS totalOrders,
                COALESCE(SUM(o.total_amount), 0) AS totalAmountSpent

            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id

            WHERE o.status = 'delivered'

            GROUP BY c.customer_id, c.full_name, c.phone, c.city

            ORDER BY totalOrders DESC

            LIMIT 1
        """)

        result = cursor.fetchone()

        if not result:
            return None

        # 🔹 Format values
        result["totalAmountSpent"] = float(result["totalAmountSpent"])

        return result

    except Exception as e:
        print(f"Error fetching top customer: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# exipiry medicines report
from datetime import date

def getExpiredMedicines():
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        cursor.execute("""
            SELECT 
                m.medicine_id AS medicineId,
                m.name,
                m.unit AS category,
                m.expiry_date AS expiryDate,

                DATEDIFF(CURDATE(), m.expiry_date) AS daysSinceExpiry,

                COALESCE(i.quantity, 0) AS stockQuantity,
                COALESCE(i.quantity, 0) * m.purchase_price AS estimatedLoss,

                s.company_name AS supplierName

            FROM medicines m
            LEFT JOIN inventory i ON m.medicine_id = i.medicine_id
            LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id

            WHERE m.expiry_date < CURDATE()
              AND m.is_active = 1

            ORDER BY m.expiry_date ASC
        """)

        data = cursor.fetchall()

        #  Format values
        for item in data:
            if item["expiryDate"]:
                item["expiryDate"] = item["expiryDate"].strftime("%Y-%m-%d")

            item["daysSinceExpiry"] = int(item["daysSinceExpiry"])
            item["estimatedLoss"] = float(item["estimatedLoss"])

        return {
            "auditDate": date.today().isoformat(),
            "totalExpired": len(data),
            "data": data
        }

    except Exception as e:
        print(f"Error fetching expired medicines: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()




# get inventory audit report (low stock + expiry)
def getInventoryAudit(threshold: int = 50):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        cursor.execute("""
            SELECT 
                m.medicine_id AS medicineId,
                m.name AS medicineName,
                COALESCE(i.quantity, 0) AS stockQuantity,
                m.expiry_date AS expiryDate,

                s.company_name AS supplierName,
                s.phone AS supplierPhone,
                s.contact_name AS contactPerson

            FROM medicines m
            JOIN inventory i ON m.medicine_id = i.medicine_id
            LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id

            WHERE m.is_active = 1
              AND i.quantity <= %s

            ORDER BY i.quantity ASC
        """, (threshold,))

        data = cursor.fetchall()

        # Format data
        for item in data:
            if item["expiryDate"]:
                item["expiryDate"] = item["expiryDate"].strftime("%Y-%m-%d")

        return {
            "threshold": threshold,
            "totalLowStockItems": len(data),
            "data": data
        }

    except Exception as e:
        print(f"Error fetching inventory audit: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()