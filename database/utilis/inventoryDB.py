
from database.connection import databaseConfig
from datetime import datetime


def getInventoryOverview():
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        cursor.execute("""
            SELECT 
                m.medicine_id AS medicineId,
                m.name,
                COALESCE(i.quantity, 0) AS stockQuantity,
                m.expiry_date AS expiryDate,

                CASE
                    WHEN COALESCE(i.quantity, 0) <= 5 THEN 'CRITICAL'
                    WHEN COALESCE(i.quantity, 0) <= 20 THEN 'LOW_STOCK'
                    ELSE 'IN_STOCK'
                END AS stockStatus

            FROM medicines m
            LEFT JOIN inventory i ON m.medicine_id = i.medicine_id
            WHERE m.is_active = 1
            ORDER BY m.name
        """)

        data = cursor.fetchall()

        # convert date → string
        for item in data:
            if item["expiryDate"]:
                item["expiryDate"] = item["expiryDate"].strftime("%Y-%m-%d")

        return data

    except Exception as e:
        print(f"Error fetching inventory: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get medicines with low stock (threshold = 50)
def getLowStockMedicines(threshold: int = 50):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        # 🔥 Correct query with strict filtering
        query = """
            SELECT 
                m.medicine_id AS medicineId,
                m.name,
                m.unit AS category,
                COALESCE(i.quantity, 0) AS stockQuantity,
                s.company_name AS supplierName,
                s.phone AS supplierPhone,
                'Stock below threshold. Reorder recommended.' AS message

            FROM medicines m
            JOIN inventory i 
                ON m.medicine_id = i.medicine_id   -- 🔥 use JOIN (not LEFT JOIN)

            LEFT JOIN suppliers s 
                ON m.supplier_id = s.supplier_id

            WHERE m.is_active = 1
              AND i.quantity <= %s      -- 🔥 STRICT FILTER

            ORDER BY i.quantity ASC;
        """

        cursor.execute(query, (threshold,))
        data = cursor.fetchall()

        return {
            "threshold": threshold,
            "alertCount": len(data),
            "data": data
        }

    except Exception as e:
        print(f"Error fetching low stock medicines: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# update inventory quantity 
from datetime import datetime

def restockMedicine(medicine_id: int, additional_qty: int, reason: str, user_id: int = None):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        # Start transaction
        db_config.start_transaction()

        # Get current stock
        cursor.execute("""
            SELECT i.quantity, m.name
            FROM inventory i
            JOIN medicines m ON i.medicine_id = m.medicine_id
            WHERE i.medicine_id = %s
            FOR UPDATE
        """, (medicine_id,))

        result = cursor.fetchone()

        if not result:
            return None, "NOT_FOUND"

        previous_stock = result["quantity"]
        medicine_name = result["name"]

        # Update stock
        cursor.execute("""
            UPDATE inventory
            SET quantity = quantity + %s
            WHERE medicine_id = %s
        """, (additional_qty, medicine_id))

        new_stock = previous_stock + additional_qty

        # Insert transaction (audit trail)
        cursor.execute("""
            INSERT INTO inventory_transactions (
                medicine_id, txn_type, quantity, notes, performed_by
            )
            VALUES (%s, 'purchase', %s, %s, %s)
        """, (medicine_id, additional_qty, reason, user_id))

        # Commit
        db_config.commit()

        return {
            "medicineId": medicine_id,
            "medicineName": medicine_name,
            "previousStock": previous_stock,
            "additionalQuantity": additional_qty,
            "newStock": new_stock,
            "updatedAt": datetime.now().isoformat()
        }, "success"

    except Exception as e:
        db_config.rollback()
        print(f"Error in restock: {e}")
        return None, "error"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()
