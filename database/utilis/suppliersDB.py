
from database.connection import databaseConfig
import mysql.connector
import json


def getSuppliers():
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        query = """
        SELECT 
            s.supplier_id AS supplierId,
            s.company_name AS supplierName,
            s.contact_name AS contactPerson,
            COUNT(m.medicine_id) AS totalMedicines
        FROM suppliers s
        LEFT JOIN medicines m 
            ON s.supplier_id = m.supplier_id
        WHERE s.is_active = 1
        GROUP BY s.supplier_id
        ORDER BY s.company_name ASC;
        """

        cursor.execute(query)
        suppliers = cursor.fetchall()

        return suppliers

    except Exception as e:
        print(f"Error fetching suppliers: {e}")
        return []

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get supplier profile with all medicines and average price
def getSupplierProfile(supplier_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        # 1. Supplier details + average price
        supplier_query = """
        SELECT 
            s.supplier_id AS supplierId,
            s.company_name AS supplierName,
            s.contact_name AS contactPerson,
            s.phone,
            COALESCE(AVG(m.sale_price), 0) AS averageMedicinePrice
        FROM suppliers s
        LEFT JOIN medicines m 
            ON s.supplier_id = m.supplier_id
        WHERE s.supplier_id = %s
        GROUP BY s.supplier_id;
        """

        cursor.execute(supplier_query, (supplier_id,))
        supplier = cursor.fetchone()

        # Supplier not found
        if not supplier:
            return None

        # 🔹 2. Medicines list
        medicines_query = """
        SELECT 
            m.medicine_id AS medicineId,
            m.name,
            c.name AS category,
            m.sale_price AS price
        FROM medicines m
        LEFT JOIN categories c 
            ON m.category_id = c.category_id
        WHERE m.supplier_id = %s
        ORDER BY m.name ASC;
        """

        cursor.execute(medicines_query, (supplier_id,))
        medicines = cursor.fetchall()

        # Attach medicines
        supplier["medicines"] = medicines

        return supplier

    except Exception as e:
        print(f"Error fetching supplier profile: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

# new supplier registration
import mysql.connector

def createSupplier(supplierName: str, contactPerson: str, phone: str):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor()

        query = """
        INSERT INTO suppliers (company_name, contact_name, phone)
        VALUES (%s, %s, %s);
        """

        cursor.execute(query, (supplierName, contactPerson, phone))
        db_config.commit()

        supplier_id = cursor.lastrowid

        return supplier_id, "success"

    except mysql.connector.Error as e:
        if e.errno == 1062:  # duplicate entry
            return str(e), "duplicate"

        return str(e), "db_error"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# update supplier details
def updateSupplier(supplier_id: int, name=None, contact=None, phone=None):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor()

        query = """
        UPDATE suppliers
        SET 
            company_name = COALESCE(%s, company_name),
            contact_name = COALESCE(%s, contact_name),
            phone        = COALESCE(%s, phone)
        WHERE supplier_id = %s
          AND is_active = 1;
        """

        cursor.execute(query, (name, contact, phone, supplier_id))
        db_config.commit()

        if cursor.rowcount == 0:
            return "Supplier not found", "not_found"

        return True, "success"

    except mysql.connector.Error as e:
        if e.errno == 1062:
            return str(e), "duplicate"
        return str(e), "db_error"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

# delete supplier (soft delete by setting is_active to 0)
def deleteSupplier(supplier_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        #  Check medicines linked
        check_query = """
        SELECT COUNT(*) AS medicineCount
        FROM medicines
        WHERE supplier_id = %s;
        """
        cursor.execute(check_query, (supplier_id,))
        result = cursor.fetchone()

        if result["medicineCount"] > 0:
            return "Supplier has linked medicines", "has_medicines"

        #  Delete (soft delete)
        delete_query = """
        UPDATE suppliers
        SET is_active = 0
        WHERE supplier_id = %s;
        """
        cursor.execute(delete_query, (supplier_id,))
        db_config.commit()

        if cursor.rowcount == 0:
            return "Supplier not found", "not_found"

        return True, "success"

    except Exception as e:
        print(f"Error deleting supplier: {e}")
        return str(e), "db_error"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# supplier medicines
def getSupplierMedicines(supplier_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        query = """
        SELECT 
            s.supplier_id AS supplierId,
            s.company_name AS supplierName,

            m.medicine_id AS medicineId,
            m.name,
            c.name AS category,
            m.sale_price AS price,

            COALESCE(i.quantity, 0) AS stockQuantity

        FROM suppliers s

        JOIN medicines m 
            ON s.supplier_id = m.supplier_id

        LEFT JOIN categories c 
            ON m.category_id = c.category_id

        LEFT JOIN inventory i 
            ON m.medicine_id = i.medicine_id

        WHERE s.supplier_id = %s
          AND s.is_active = 1
          AND m.is_active = 1

        ORDER BY m.name ASC;
        """

        cursor.execute(query, (supplier_id,))
        rows = cursor.fetchall()

        if not rows:
            return None

        # Extract supplier info
        supplier_info = {
            "supplierId": rows[0]["supplierId"],
            "supplierName": rows[0]["supplierName"]
        }

        # Extract medicines
        medicines = []
        for row in rows:
            medicines.append({
                "medicineId": row["medicineId"],
                "name": row["name"],
                "category": row["category"],
                "price": float(row["price"]),
                "stockQuantity": row["stockQuantity"]
            })

        return {
            **supplier_info,
            "count": len(medicines),
            "data": medicines
        }

    except Exception as e:
        print(f"Error fetching supplier medicines: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# remove supplier from medicine (set supplier_id to null)
