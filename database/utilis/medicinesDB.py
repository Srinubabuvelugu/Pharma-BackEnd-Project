from database.connection import databaseConfig


# get all medicines
def getMedicines(page=0, size=10, sort="medicine_id", order="asc",
                 category=None, supplierId=None,
                 minPrice=None, maxPrice=None):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        base_query = """
        SELECT 
            m.medicine_id AS medicineId,
            m.name,
            c.name AS category,
            s.company_name AS supplierName,
            m.sale_price AS price,
            m.expiry_date AS expiryDate,
            COALESCE(i.quantity, 0) AS stockQuantity
        FROM medicines m
        LEFT JOIN categories c ON m.category_id = c.category_id
        LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id
        LEFT JOIN inventory i ON m.medicine_id = i.medicine_id
        WHERE m.is_active = 1
        """

        count_query = """
        SELECT COUNT(*) AS total FROM medicines m
        LEFT JOIN categories c ON m.category_id = c.category_id
        WHERE m.is_active = 1
        """

        filters = []
        values = []

        # Filters
        if category:
            filters.append("c.name = %s")
            values.append(category)

        if supplierId:
            filters.append("m.supplier_id = %s")
            values.append(supplierId)

        if minPrice:
            filters.append("m.sale_price >= %s")
            values.append(minPrice)

        if maxPrice:
            filters.append("m.sale_price <= %s")
            values.append(maxPrice)

        if filters:
            filter_query = " AND " + " AND ".join(filters)
            base_query += filter_query
            count_query += filter_query

        # Sorting (safe)
        allowed_sort = ["medicine_id", "name", "sale_price", "expiry_date"]
        if sort not in allowed_sort:
            sort = "medicine_id"

        order = "ASC" if order.lower() == "asc" else "DESC"

        base_query += f" ORDER BY m.{sort} {order}"

        # Pagination
        offset = page * size
        base_query += " LIMIT %s OFFSET %s"
        values.extend([size, offset])

        # Execute main query
        cursor.execute(base_query, tuple(values))
        data = cursor.fetchall()

        # Execute count query
        cursor.execute(count_query, tuple(values[:-2] if filters else ()))
        total = cursor.fetchone()["total"]

        return data, total

    except Exception as e:
        print(f"Error fetching medicines: {e}")
        return [], 0

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get medicine details by id
def getMedicineById(medicine_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        query = """
        SELECT 
            m.medicine_id AS medicineId,
            m.name,
            m.generic_name AS genericName,

            c.name AS category,

            s.supplier_id AS supplierId,
            s.company_name AS supplierName,
            s.contact_name AS contactPerson,
            s.phone AS supplierPhone,

            m.unit AS unit,
            m.purchase_price AS purchasePrice,
            m.sale_price AS salePrice,
            m.manufacture_date AS manufactureDate,
            m.expiry_date AS expiryDate,
            m.requires_prescription AS requiresPrescription,

            COALESCE(i.quantity, 0) AS stockQuantity,
            COALESCE(i.reorder_level, 0) AS reorderLevel,
            COALESCE(i.reorder_qty, 0) AS reorderQty

        FROM medicines m
        LEFT JOIN categories c ON m.category_id = c.category_id
        LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id
        LEFT JOIN inventory i ON m.medicine_id = i.medicine_id

        WHERE m.medicine_id = %s
          AND m.is_active = 1;
        """

        cursor.execute(query, (medicine_id,))
        medicine = cursor.fetchone()

        #  No medicine found
        if not medicine:
            return None

        # Build supplier object (safe)
        supplier = None
        if medicine.get("supplierId") is not None:
            supplier = {
                "supplierId": medicine.pop("supplierId"),
                "supplierName": medicine.pop("supplierName"),
                "contactPerson": medicine.pop("contactPerson"),
                "phone": medicine.pop("supplierPhone")
            }
        else:
            # Remove unused keys if supplier is null
            medicine.pop("supplierId", None)
            medicine.pop("supplierName", None)
            medicine.pop("contactPerson", None)
            medicine.pop("supplierPhone", None)

        medicine["supplier"] = supplier

        #  Convert boolean field
        medicine["requiresPrescription"] = bool(medicine.get("requiresPrescription", 0))

        return medicine

    except Exception as e:
        print(f"Error fetching medicine: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

# create medicine
def addMedicine(data: dict):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor()

        # 🔹 Step 1: Insert medicine
        medicine_query = """
        INSERT INTO medicines (
            name,
            generic_name,
            category_id,
            supplier_id,
            batch_number,
            unit,
            pack_size,
            mrp,
            purchase_price,
            sale_price,
            gst_percent,
            manufacture_date,
            expiry_date,
            requires_prescription
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """

        medicine_values = (
            data["name"],
            data.get("generic_name"),
            data.get("category_id"),
            data.get("supplier_id"),
            data["batch_number"],
            data.get("unit", "tablet"),
            data.get("pack_size", 1),
            data["mrp"],
            data["purchase_price"],
            data["sale_price"],
            data.get("gst_percent", 0),
            data.get("manufacture_date"),
            data["expiry_date"],
            data.get("requires_prescription", 0)
        )

        cursor.execute(medicine_query, medicine_values)
        medicine_id = cursor.lastrowid

        # Insert inventory
        inventory_query = """
        INSERT INTO inventory (
            medicine_id,
            quantity,
            reorder_level,
            reorder_qty
        )
        VALUES (%s, %s, %s, %s);
        """

        inventory_values = (
            medicine_id,
            data.get("quantity", 0),
            data.get("reorder_level", 10),
            data.get("reorder_qty", 50)
        )

        cursor.execute(inventory_query, inventory_values)

        db_config.commit()

        return medicine_id, "success"

    except Exception as e:
        db_config.rollback()
        print(f"Error adding medicine: {e}")
        return None, "error"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

            
# update medicine  stock, price, expiry date etc
def updateMedicine(medicine_id: int, data: dict):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor()

        # Update medicine table
        medicine_query = """
        UPDATE medicines
        SET 
            name = COALESCE(%s, name),
            category_id = COALESCE(%s, category_id),
            sale_price = COALESCE(%s, sale_price),
            expiry_date = COALESCE(%s, expiry_date),
            supplier_id = COALESCE(%s, supplier_id)
        WHERE medicine_id = %s
          AND is_active = 1;
        """

        cursor.execute(medicine_query, (
            data.get("name"),
            data.get("category_id"),
            data.get("price"),
            data.get("expiryDate"),
            data.get("supplierId"),
            medicine_id
        ))

        if cursor.rowcount == 0:
            return None, "not_found"

        #  Update inventory
        inventory_query = """
        UPDATE inventory
        SET 
            quantity = COALESCE(%s, quantity),
            last_updated = NOW()
        WHERE medicine_id = %s;
        """

        cursor.execute(inventory_query, (
            data.get("stockQuantity"),
            medicine_id
        ))

        db_config.commit()

        return {
            "medicineId": medicine_id,
            "price": data.get("price"),
            "stockQuantity": data.get("stockQuantity")
        }, "success"

    except Exception as e:
        db_config.rollback()
        print(f"Error updating medicine: {e}")
        return None, "db_error"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

# remove medicine (soft delete)
def removeMedicineFromInventory(medicine_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        # Check if medicine is used in orders
        check_query = """
        SELECT COUNT(*) AS orderCount
        FROM order_items
        WHERE medicine_id = %s;
        """
        cursor.execute(check_query, (medicine_id,))
        result = cursor.fetchone()

        if result["orderCount"] > 0:
            return None, "linked_to_orders"

        # Delete inventory
        cursor.execute(
            "DELETE FROM inventory WHERE medicine_id = %s",
            (medicine_id,)
        )

        # Soft delete medicine
        cursor.execute(
            "UPDATE medicines SET is_active = 0 WHERE medicine_id = %s",
            (medicine_id,)
        )

        db_config.commit()

        if cursor.rowcount == 0:
            return None, "not_found"

        return {
            "medicineId": medicine_id
        }, "success"

    except Exception as e:
        db_config.rollback()
        print(f"Error removing medicine: {e}")
        return None, "db_error"

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

# fet medicines by category
def getMedicinesByCategory(category: str, page=0, size=10, sort="name", order="asc"):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        base_query = """
        SELECT 
            m.medicine_id AS medicineId,
            m.name,
            m.generic_name AS genericName,
            c.name AS category,
            s.company_name AS supplierName,
            m.sale_price AS price,
            COALESCE(i.quantity, 0) AS stockQuantity
        FROM medicines m
        JOIN categories c ON m.category_id = c.category_id
        LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id
        LEFT JOIN inventory i ON m.medicine_id = i.medicine_id
        WHERE m.is_active = 1
          AND c.name = %s
        """

        count_query = """
        SELECT COUNT(*) AS total
        FROM medicines m
        JOIN categories c ON m.category_id = c.category_id
        WHERE m.is_active = 1
          AND c.name = %s
        """

        values = [category]

        # 🔹 Sorting safety
        allowed_sort = ["name", "sale_price", "expiry_date"]
        if sort not in allowed_sort:
            sort = "name"

        order = "ASC" if order.lower() == "asc" else "DESC"

        base_query += f" ORDER BY m.{sort} {order}"

        # 🔹 Pagination
        offset = page * size
        base_query += " LIMIT %s OFFSET %s"
        values.extend([size, offset])

        # 🔹 Execute main query
        cursor.execute(base_query, tuple(values))
        data = cursor.fetchall()

        # 🔹 Count query
        cursor.execute(count_query, (category,))
        total = cursor.fetchone()["total"]

        return data, total

    except Exception as e:
        print(f"Error fetching category medicines: {e}")
        return [], 0

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get medicines by supplierid
def getMedicinesBySupplierId(supplier_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        query = """
        SELECT 
            s.supplier_id AS supplierId,
            s.company_name AS supplierName,

            m.medicine_id AS medicineId,
            m.name,
            m.unit AS category,
            m.sale_price AS price

        FROM suppliers s
        LEFT JOIN medicines m 
            ON s.supplier_id = m.supplier_id
            AND m.is_active = 1

        WHERE s.supplier_id = %s;
        """

        cursor.execute(query, (supplier_id,))
        rows = cursor.fetchall()

        if not rows:
            return None

        # 🔹 Extract supplier info
        supplier_info = {
            "supplierId": rows[0]["supplierId"],
            "supplierName": rows[0]["supplierName"]
        }

        # 🔹 Build medicines list
        medicines = []
        for row in rows:
            if row["medicineId"] is not None:
                medicines.append({
                    "medicineId": row["medicineId"],
                    "name": row["name"],
                    "category": row["category"],
                    "price": float(row["price"])
                })

        return {
            "supplierId": supplier_info["supplierId"],
            "supplierName": supplier_info["supplierName"],
            "count": len(medicines),
            "data": medicines
        }

    except Exception as e:
        print(f"Error fetching medicines by supplier: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get medcines by min and max price range
def getMedicinesByPriceRange(min_price: float, max_price: float, page=0, size=10, sort="sale_price", order="asc"):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)

        base_query = """
        SELECT 
            m.medicine_id AS medicineId,
            m.name,
            m.generic_name AS genericName,
            c.name AS category,
            s.company_name AS supplierName,
            m.sale_price AS price,
            m.expiry_date AS expiryDate,
            COALESCE(i.quantity, 0) AS stockQuantity

        FROM medicines m
        LEFT JOIN categories c ON m.category_id = c.category_id
        LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id
        LEFT JOIN inventory i ON m.medicine_id = i.medicine_id

        WHERE m.is_active = 1
          AND m.sale_price BETWEEN %s AND %s
        """

        count_query = """
        SELECT COUNT(*) AS total
        FROM medicines
        WHERE is_active = 1
          AND sale_price BETWEEN %s AND %s
        """

        values = [min_price, max_price]

        #  safe sorting
        allowed_sort = ["name", "sale_price", "expiry_date"]
        if sort not in allowed_sort:
            sort = "sale_price"

        order = "ASC" if order.lower() == "asc" else "DESC"

        base_query += f" ORDER BY m.{sort} {order}"

        # pagination
        offset = page * size
        base_query += " LIMIT %s OFFSET %s"
        values.extend([size, offset])

        cursor.execute(base_query, tuple(values))
        data = cursor.fetchall()

        cursor.execute(count_query, (min_price, max_price))
        total = cursor.fetchone()["total"]

        return data, total

    except Exception as e:
        print(f"Error filtering medicines by price: {e}")
        return [], 0

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()