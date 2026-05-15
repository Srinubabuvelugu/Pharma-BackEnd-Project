
from database.connection import databaseConfig
import mysql.connector
import json


#get all customers
def getAllCustomers(page: int = 0, size: int = 10, order:str="asc", city: str = None):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)
        get_all_customers_query = """
            SELECT 
                customer_id AS customerId,
                full_name AS name,
                phone,
                city
            FROM customers
            WHERE is_active = 1
                AND (%s IS NULL OR city LIKE CONCAT('%', %s, '%'))
            ORDER BY customer_id ASC
            LIMIT %s OFFSET %s;
        """
        offset = page * size
        cursor.execute(get_all_customers_query, (city, city, size, offset))
        customers = cursor.fetchall()
        return customers
    except Exception as e:
        print(f"Error occurred while fetching all customers: {e}")
        return []
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# get customer by id
""" response format:
        "status": "success",
        "data": {
        "customerId": 1,
        "name": "Rahul Sharma",
        "phone": "9876543210",
        "city": "Mumbai",
        "totalOrders": 2,
        "totalAmountSpent": 950.00"""
def getCustomerById(customer_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)
        get_customer_query = """
            SELECT 
            c.customer_id AS customerId,
            c.full_name AS name,
            c.phone,
            c.city,
            
            COUNT(o.order_id) AS totalOrders,
            COALESCE(SUM(o.total_amount), 0) AS totalAmountSpent

        FROM customers c

        LEFT JOIN orders o 
            ON c.customer_id = o.customer_id
            AND o.status != 'cancelled'   -- optional (recommended)

        WHERE c.customer_id = %s
            AND c.is_active = 1

        GROUP BY c.customer_id;
        """
        cursor.execute(get_customer_query, (customer_id,))
        customer = cursor.fetchone()
        return customer
    except Exception as e:
        print(f"Error occurred while fetching customer by ID: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# register new customer
def createCustomer(name: str, phone: str, city: str):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor()
        insert_customer_query = """
            INSERT INTO customers (full_name, phone, city)
            VALUES (%s, %s, %s);
        """
        cursor.execute(insert_customer_query, (name, phone, city))
        db_config.commit()
        new_customer_id = cursor.lastrowid
        return new_customer_id, "success"
    except mysql.connector.Error as e:
        if e.errno == 1062:  # Duplicate entry error code
            print(f"Error: A customer with the same phone number already exists.")
            return False, "duplicate"
    except Exception as e:  
        print(f"Error occurred while creating new customer: {e}")
        return e, "error"
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# update customer city or phone
def updateCustomer(customer_id: int, name: str = None, phone: str = None, city: str = None):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor()
        
       
        update_cutomer_query = """UPDATE customers SET 
                full_name = COALESCE(%s, full_name),
                phone = COALESCE(%s, phone),
                city = COALESCE(%s, city)
            WHERE customer_id = %s AND is_active = 1;"""
        cursor.execute(update_cutomer_query, (name if name else None, phone if phone else None, city if city else None, customer_id))
        db_config.commit()
        if cursor.rowcount == 1:
            return True

    except Exception as e:
        print(f"Error occurred while updating customer: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# delete customer (soft delete - set is_active to 0)
def deleteCustomer(customer_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor()
        delete_customer_query = """
            UPDATE customers
            SET is_active = 0
            WHERE customer_id = %s
            AND NOT EXISTS (
                SELECT 1 
                FROM orders 
                WHERE customer_id = %s
                AND status IN ('pending','confirmed','dispatched')
            );
        """
        cursor.execute(delete_customer_query, (customer_id,customer_id))
        db_config.commit()
        if cursor.rowcount == 1:
            return True
        else:
            return False
    except Exception as e:
        print(f"Error occurred while deleting customer: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()


# customer orders and each order details
def getCustomerOrders(customer_id: int):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)
        get_customer_orders_query = """SELECT 
            c.customer_id AS customerId,
            c.full_name AS customerName,

            COUNT(DISTINCT o.order_id) AS totalOrders,

            JSON_ARRAYAGG(
                JSON_OBJECT(
                    'orderId', o.order_id,
                    'orderDate', o.order_date,
                    'orderTotal', o.total_amount,
                    'paymentMode', o.payment_method,
                    'orderStatus', o.status,
                    'items', (
                        SELECT JSON_ARRAYAGG(
                            JSON_OBJECT(
                                'medicineId', oi.medicine_id,
                                'medicineName', m.name,
                                'quantity', oi.quantity,
                                'subtotal', oi.total_price
                            )
                        )
                        FROM order_items oi
                        JOIN medicines m 
                            ON oi.medicine_id = m.medicine_id
                        WHERE oi.order_id = o.order_id
                    )
                )
            ) AS data

        FROM customers c

        LEFT JOIN orders o 
            ON c.customer_id = o.customer_id

        WHERE c.customer_id = %s

        GROUP BY c.customer_id;"""
        
        cursor.execute(get_customer_orders_query, (customer_id,))
        result = cursor.fetchone()
        # print("Raw result from DB:", result)  # Debugging line

        if result and result["data"]:
            result["data"] = json.loads(result["data"])
        return result

        
    except Exception as e:
        print(f"Error occurred while fetching customer orders: {e}")
        return []
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()

# top customers by total amount spent
def getTopSpenders(limit: int = 5):
    try:
        db_config = databaseConfig()
        cursor = db_config.cursor(dictionary=True)
        top_spenders_query = """
            SELECT 
                c.customer_id AS customerId,
                c.full_name AS name,
                c.phone,
                c.city,

                COUNT(o.order_id) AS totalOrders,
                COALESCE(SUM(o.total_amount), 0) AS totalAmountSpent

            FROM customers c

            JOIN orders o 
                ON c.customer_id = o.customer_id

            WHERE c.is_active = 1
                AND o.status IN ('delivered')   -- consider only completed orders

            GROUP BY c.customer_id

            ORDER BY totalAmountSpent DESC

            LIMIT %s;
        """
        cursor.execute(top_spenders_query, (limit,))
        top_spenders = cursor.fetchall()
        print("Top spenders fetched from DB:", top_spenders)  # Debugging line
        return top_spenders
    except Exception as e:
        print(f"Error occurred while fetching top spenders: {e}")
        return []
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db_config' in locals():
            db_config.close()