from database.connection import databaseConfig


def globalSearch(query: str, search_type: str = "all"):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True, buffered=True)

        keyword = f"%{query}%"

        medicines = []
        suppliers = []

        # 🔹 Search medicines
        if search_type in ["all", "medicines"]:
            cursor.execute("""
                SELECT 
                    m.medicine_id AS medicineId,
                    m.name,
                    m.unit AS category,
                    m.sale_price AS price,
                    s.company_name AS supplier
                FROM medicines m
                LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id
                WHERE m.is_active = 1
                  AND m.name LIKE %s
            """, (keyword,))
            medicines = cursor.fetchall()

        # 🔹 Search suppliers
        if search_type in ["all", "suppliers"]:
            cursor.execute("""
                SELECT 
                    s.supplier_id AS supplierId,
                    s.company_name AS supplierName,
                    s.contactPerson,
                    s.phone
                FROM suppliers s
                WHERE s.company_name LIKE %s
            """, (keyword,))
            suppliers = cursor.fetchall()

        total_hits = len(medicines) + len(suppliers)

        return {
            "query": query,
            "results": {
                "medicines": medicines,
                "suppliers": suppliers,
                "totalHits": total_hits
            }
        }

    except Exception as e:
        print(f"Error in global search: {e}")
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()