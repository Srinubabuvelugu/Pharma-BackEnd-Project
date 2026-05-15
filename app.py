import code

from flask import Flask, jsonify, request

# database imports
from database import createTables
from database import getAllCustomers, getCustomerById, createCustomer, updateCustomer, deleteCustomer, getTopSpenders, getCustomerOrders

from database import getSuppliers




app = Flask(__name__)

# List all customers — filterable by city
# Query params: page, size, sort, order, city
# user data return format: { "customerId": 1, "name": "Rahul Sharma", "phone": "9876543210", "city":"Mumbai" }
@app.route("/api/customers", methods=["GET"])
def get_customers():
    page = int(request.args.get("page", 0))
    size = int(request.args.get("size", 10))
    sort = request.args.get("sort", "id")
    order = request.args.get("order", "asc")
    city = request.args.get("city", None)
    # get data from database with pagination, sorting and filtering
    data = getAllCustomers(page=page, size=size, order=order, city=city)
    # print(data)
    return jsonify({
            "status": "success",
            "totalElements": len(data),
            "page": page,
            "size": size,
            "data": data
            })

# data return format: data": {"customerId": 1, "name": "Rahul Sharma", "phone": "9876543210","city": "Mumbai", "totalOrders": 2,"totalAmountSpent": 950.00}
# if id not found in database return 404 with {"status": "error", "message": "CUSTOMER_NOT_FOUND","message": "No customer found with ID: 99"}
@app.route("/api/customers/<int:customer_id>", methods=["GET"])  
def get_customer(customer_id: int):
    # get customer data from database
    data = getCustomerById(customer_id)
    
    if not data:
        return jsonify({
            "status": "error",
            "code": "CUSTOMER_NOT_FOUND",
            "message": f"No customer found with ID: {customer_id}"
        }), 404
    return jsonify({
            "status": "success",
            "data": data
            }), 200

# register new customer
# request body format: {"name": "Rahul Sharma", "phone": "9876543210","city": "Mumbai"}
"""response format: {
                    "status": "success",
                    "message": "Customer registered successfully",
                    "data": {
                    "customerId": 6,
                    "name": "Kiran Desai",
                    "phone": "9011223344",
                    "city": "Pune"
                    }
                    }"""
@app.route("/api/customers", methods=["POST"])
def create_customer():
    data = request.get_json()
    name = data.get("name")
    phone = data.get("phone")
    city = data.get("city")
    # insert customer data into database and get the new customer id

    new_customer_id, status = createCustomer(name=name, phone=phone, city=city)
    if new_customer_id and status == "success":
        return jsonify({
                "status": "success",
                "message": "Customer registered successfully",
                "data": {
                    "customerId": new_customer_id,
                    "name": name,
                    "phone": phone,
                    "city": city
                }
            }), 201
    elif new_customer_id == False:
        return jsonify({
                "status": "error",
                "code": "DUPLICATE_PHONE ",
                "message": "Customer phone number already registered"
            }), 409
    else:
        return jsonify({
                "status": "error",
                "code": "DATABASE_ERROR",
                "message": f"An error occurred while registering the customer: {status}"
            }), 500
    

# update customer details - city or phone
# request body format: { "name": "Rahul Sharma", "phone": "9876543210","city": "Mumbai"}
# response format: { status": "success", "message": "Customer Profile updated successfully", "data": { "customerId": 6, "city": "Nashik" } }
@app.route("/api/customers/<int:customer_id>", methods=["PUT"])
def update_customer(customer_id: int):
    data = request.get_json()
    name = data.get("name")
    phone = data.get("phone")
    city = data.get("city")
    # update customer data in database
    response = updateCustomer(customer_id=customer_id, name=name, phone=phone, city=city)
    if response == True:

        updated_data = {
            "customerId": customer_id
        }

        # Add only updated fields
        if name is not None:
            updated_data["name"] = name

        if phone is not None:
            updated_data["phone"] = phone

        if city is not None:
            updated_data["city"] = city

        return jsonify({
            "status": "success",
            "message": "Customer Profile updated successfully",
            "data": updated_data
        }), 200


# Remove customer - blocked if orders exist, else deleted from database
@app.route("/api/customers/<int:customer_id>", methods=["DELETE"])
def delete_customer(customer_id: int):
    # check if customer has orders in database

    has_orders = deleteCustomer(customer_id=customer_id)
    if has_orders:
        # block customer in database
        return jsonify({
                "status": "error",
                "code": "CUSTOMER_HAS_ORDERS",
                "message": "Cannot delete customer with existing orders. Cancel orders first."
            }), 400
    else:
        # delete customer from database
        return jsonify({
                "status": "success", 
                "message": f"Customer with ID {customer_id} deleted successfully" 
            }), 200
    
# my orders page for customer - list of orders with order details and total amount spent
# Full order history — My Orders page
@app.route("/api/customers/<int:customer_id>/orders", methods=["GET"])
def get_customer_orders(customer_id: int):
    # get customer orders from database
    orders = getCustomerOrders(customer_id=customer_id)

    return jsonify({
            "status": "success",
            "customerId": customer_id,
            "customerName": orders["customerName"] if orders else None,
            "totalOrders": len(orders) if orders else 0,
            "data": [
                {
                    "orderId": order["orderId"],
                    "orderDate": order["orderDate"],
                    "orderStatus": order["orderStatus"],
                    "totalAmount": order["orderTotal"],
                    "items": order["items"]
                } for order in orders.get("data", [])
            ]
            }), 200


# Top customers by total amount spent — loyalty programs
@app.route("/api/customers/top-spenders", methods=["GET"])
def get_top_spenders():
    # get top spenders from database
    limit =int(request.args.get("limit", 5))
    top_spenders = getTopSpenders(limit=limit)
    return jsonify({
            "status": "success",
            "data": top_spenders
            }), 200


# -------------------------------------------------------------------------------------------
#                                   SUPPLIERS routes
# -------------------------------------------------------------------------------------------     
# 

from utils.responses import success_response, error_response
from database import getSuppliers, getSupplierProfile, createSupplier, updateSupplier, deleteSupplier, getSupplierMedicines
# List all suppliers — with medicine count
@app.route("/api/suppliers", methods=["GET"])
def get_suppliers():
    # get suppliers from database
    suppliers = getSuppliers()
    if suppliers:

        return success_response(data=suppliers,count = len(suppliers))
    else:
        return error_response(message="No suppliers found", error_code="SUPPLIERS_NOT_FOUND", status=404)



# Supplier profile with all medicines and average price
@app.route("/api/suppliers/<int:supplier_id>", methods=["GET"])
def get_supplier_profile(supplier_id: int):
    # get supplier profile from database
    supplier = getSupplierProfile(supplier_id=supplier_id)
    if not supplier:
        return error_response(
            message=f"No supplier exists for the given {supplier_id}", 
            error_code="SUPPLIER_NOT_FOUND",
            status=404)
    return success_response(data=supplier)


# register new supplier
@app.route("/api/suppliers", methods=["POST"])
def create_supplier():
    data = request.get_json()

    supplierName = data.get("supplierName")
    contactPerson = data.get("contactPerson")
    phone = data.get("phone")

    #  basic validation
    if not supplierName or not phone:
        return error_response(
            error_code="VALIDATION_ERROR",
            message="supplierName and phone are required",
            status=400
        )

    supplier_id, status = createSupplier(
        supplierName=supplierName,
        contactPerson=contactPerson,
        phone=phone
    )

    if status == "success":
        return success_response(
            message="Supplier registered successfully",
            data={
                "supplierId": supplier_id,
                "supplierName": supplierName
            },
            status=201
        )

    elif status == "duplicate":
        return error_response(
            error_code="DUPLICATE_PHONE",
            message="Supplier with same phone already exists",
            status=409,
            errors= [{"Field": "phone", "Message": supplier_id}] # it is error message from database function to specify which field is duplicate
        )

    else:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Failed to create supplier",
            status=500,
            errors= [{"Message": supplier_id}]
        )
    

# update supplier details - contact person or phone
@app.route("/api/suppliers/<int:supplier_id>", methods=["PUT"])
def update_supplier(supplier_id: int):
    data = request.get_json()

    name = data.get("supplierName")
    contact = data.get("contactPerson")
    phone = data.get("phone")

    #  At least one field required
    if not any([name, contact, phone]):
        return error_response(
            error_code="VALIDATION_ERROR",
            message="At least one field (supplierName, contactPerson, phone) is required",
            status=400,
            errors=[{"Field": "supplierName/contactPerson/phone", "Message": "At least one field must be provided for update"}]
        )

    result, status = updateSupplier(
        supplier_id=supplier_id,
        name=name,
        contact=contact,
        phone=phone
    )

    if status == "success":
        updated_data = {"supplierId": supplier_id}

        if name is not None:
            updated_data["supplierName"] = name
        if contact is not None:
            updated_data["contactPerson"] = contact
        if phone is not None:
            updated_data["phone"] = phone

        return success_response(
            message="Supplier updated successfully",
            data=updated_data
        )

    elif status == "duplicate":
        return error_response(
            error_code="DUPLICATE_PHONE",
            message="Phone already exists for another supplier",
            status=409,
            errors=[{"Field": "phone", "Message": result}] # it is error message from database function to specify which field is duplicate
        )

    elif status == "not_found":
        return error_response(
            error_code="SUPPLIER_NOT_FOUND",
            message=f"No supplier found with ID: {supplier_id}",
            status=404
        )

    else:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Failed to update supplier",
            status=500
        )

# delete supplier - only if no medicines linked, else return error
@app.route("/api/suppliers/<int:supplier_id>", methods=["DELETE"])
def remove_supplier(supplier_id: int):
    result, status = deleteSupplier(supplier_id)

    if status == "success":
        return success_response(
            message=f"Supplier with ID {supplier_id} deleted successfully",
        )

    elif status == "has_medicines":
        return error_response(
            error_code="SUPPLIER_HAS_MEDICINES",
            message="Cannot delete supplier with existing medicines. Reassign medicines first.",
            status=400,
            errors=[{"Field": "supplierId", "Message": result}] # it is error message from database function to specify which medicines are linked
        )

    elif status == "not_found":
        return error_response(
            error_code="SUPPLIER_NOT_FOUND",
            message=f"No supplier found with ID: {supplier_id}",
            status=404,
            errors=[{"Field": "supplierId", "Message": result}] # it is error message from database function to specify that supplier id not found
        )

    else:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Failed to delete supplier",
            status=500,
            errors=[{"Message": result}] # it is error message from database function to specify the error
        )
    

# List medicines supplied by a supplier with price and stock details
@app.route("/api/suppliers/<int:supplier_id>/medicines", methods=["GET"])
def get_supplier_medicines(supplier_id: int):

    result = getSupplierMedicines(supplier_id)

    if not result:
        return error_response(
            error_code="SUPPLIER_OR_MEDICINES_NOT_FOUND",
            message=f"No medicines found for supplier ID: {supplier_id}",
            status=404
        )

    return success_response(
        data=result["data"],
        supplierId=result["supplierId"],
        supplierName=result["supplierName"],
        count=result["count"]
    )



# -------------------------------------------------------------------------------------------
#                                   MEDICINES routes
# -------------------------------------------------------------------------------------------     
# 

from database import getMedicines, getMedicineById, addMedicine, updateMedicine, removeMedicineFromInventory
from database import getMedicinesByCategory, getMedicinesBySupplierId,getMedicinesByPriceRange


@app.route("/api/medicines", methods=["GET"])
def list_medicines():

    page = int(request.args.get("page", 0))
    size = int(request.args.get("size", 10))
    sort = request.args.get("sort", "medicine_id")
    order = request.args.get("order", "asc")

    category = request.args.get("category")
    supplierId = request.args.get("supplierId")
    minPrice = request.args.get("minPrice")
    maxPrice = request.args.get("maxPrice")

    data, total = getMedicines(
        page, size, sort, order,
        category, supplierId,
        minPrice, maxPrice
    )

    totalPages = (total + size - 1) // size

    return success_response(
        data=data,
        page=page,
        size=size,
        totalElements=total,
        totalPages=totalPages
    )


@app.route("/api/medicines/<int:medicine_id>", methods=["GET"])
def get_medicine(medicine_id: int):

    medicine = getMedicineById(medicine_id)

    if not medicine:
        return error_response(
            error_code="MEDICINE_NOT_FOUND",
            message=f"No medicine found with ID: {medicine_id}",
            status=404
        )

    return success_response(data=medicine)


# add medicine
@app.route("/api/medicines", methods=["POST"])
def create_medicine():

    data = request.get_json()
    print("Received medicine data:", data)  # Debugging statement

    required_fields = ["name", "category_id","supplier_id", "batch_number", "mrp", "purchase_price", "sale_price", "expiry_date"]

    for field in required_fields:
        if field not in data:
            return error_response(
                error_code="VALIDATION_ERROR",
                message=f"{field} is required",
                status=400
            )

    medicine_id, status = addMedicine(data)

    if status == "success":
        return success_response(
            message="Medicine added to inventory successfully",
            data={"medicineId": medicine_id,
                  "name": data.get("name"),
                  "Price": data.get("sale_price"),
                  "StackQuantity": data.get("stockQuantity", 0),
                  "expiryDate": data.get("expiry_date"),
                  "supplierId": data.get("supplierId"),
                  "category": data.get("category")},
            status=201
        )

    return error_response(
        error_code="DATABASE_ERROR",
        message="Failed to add medicine",
        status=500
    )


# update medicine - can update price, stock quantity and expiry date
@app.route("/api/medicines/<int:medicine_id>", methods=["PUT"])
def update_medicine(medicine_id: int):

    data = request.get_json()

    result, status = updateMedicine(medicine_id, data)

    if status == "success":
        return success_response(
            message="Medicine updated successfully",
            data=result
        )

    elif status == "not_found":
        return error_response(
            error_code="MEDICINE_NOT_FOUND",
            message=f"No medicine found with ID: {medicine_id}",
            status=404
        )

    else:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Failed to update medicine",
            status=500
        )

# remove medicine - only if no orders linked, else return error
@app.route("/api/medicines/<int:medicine_id>", methods=["DELETE"])
def delete_medicine(medicine_id: int):

    result, status = removeMedicineFromInventory(medicine_id)

    if status == "success":
        return success_response(
            message="Medicine removed from inventory successfully",
            data=result
        )

    elif status == "linked_to_orders":
        return error_response(
            error_code="MEDICINE_IN_USE",
            message="Cannot delete medicine as it is linked to orders",
            status=400
        )

    elif status == "not_found":
        return error_response(
            error_code="MEDICINE_NOT_FOUND",
            message=f"No medicine found with ID: {medicine_id}",
            status=404
        )

    else:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Failed to remove medicine",
            status=500
        )
    

# get medicines by category name
@app.route("/api/medicines/category/by-category/<string:category>", methods=["GET"])
def medicines_by_category(category):

    page = int(request.args.get("page", 0))
    size = int(request.args.get("size", 10))
    sort = request.args.get("sort", "name")
    order = request.args.get("order", "asc")

    data, total = getMedicinesByCategory(category, page, size, sort, order)

    if not data:
        return error_response(
            error_code="NO_MEDICINES_FOUND",
            message=f"No medicines found for category: {category}",
            status=404
        )

    totalPages = (total + size - 1) // size

    return success_response(
        data=data,
        page=page,
        size=size,
        totalElements=total,
        totalPages=totalPages
    )

# get medicines by supplier id
@app.route("/api/medicines/by-supplier/<int:supplier_id>", methods=["GET"])
def get_supplier_medicines_id(supplier_id):

    result = getMedicinesBySupplierId(supplier_id)

    if not result:
        return error_response(
            code="SUPPLIER_NOT_FOUND",
            message=f"No supplier found with ID: {supplier_id}",
            status_code=404
        )

    return success_response(**result)


# get medicines by price range
@app.route("/api/medicines/filter/price-range", methods=["GET"])
def filter_medicines_by_price():

    min_price = request.args.get("min")
    max_price = request.args.get("max") # it raising error if max price is not provided
    if not min_price:
        min_price = 0.0
    else:
        min_price = float(min_price)
    if not max_price:
        max_price = float(99999.99)
    else:        
        max_price = float(max_price)

    page = int(request.args.get("page", 0))
    size = int(request.args.get("size", 10))
    sort = request.args.get("sort", "sale_price")
    order = request.args.get("order", "asc")

    data, total = getMedicinesByPriceRange(
        min_price, max_price, page, size, sort, order
    )

    if not data:
        return error_response(
            code="NO_MEDICINES_FOUND",
            message="No medicines found in given price range",
            status_code=404
        )

    totalPages = (total + size - 1) // size

    return success_response(
        data=data,
        page=page,
        size=size,
        totalElements=total,
        totalPages=totalPages,
        min_price = min_price,
        max_price = max_price 
    )


# -------------------------------------------------------------------------------------------
#                                   Orders routes
# -------------------------------------------------------------------------------------------     
# 

from database import placeOrder, getOrderDetails, getAllOrders, getOrdersByDateRange, cancelOrder, getOrdersByPaymentMode
from database import getInvoice


@app.route("/api/orders", methods=["POST"])
def create_order():

    data = request.get_json()

    # assume logged-in user
    user_id = 1  

    result, status = placeOrder(data, user_id)

    if status == "success":
        return success_response(
            message="Order placed successfully",
            data=result,
            status=201
        )

    elif status == "INSUFFICIENT_STOCK":
        return error_response(
            error_code="INSUFFICIENT_STOCK",
            message="One or more medicines are out of stock",
            status=400
        )

    elif status == "MEDICINE_NOT_FOUND":
        return error_response(
            error_code="MEDICINE_NOT_FOUND",
            message="Invalid medicine in order",
            status=404
        )

    else:
        return error_response(
            error_code="ORDER_FAILED",
            message="Failed to place order",
            status=500
        )


@app.route("/api/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):

    result = getOrderDetails(order_id)

    if not result:
        return error_response(
            error_code="ORDER_NOT_FOUND",
            message=f"No order found with ID: {order_id}",
            status=404
        )

    return success_response(data=result)


@app.route("/api/orders", methods=["GET"])
def get_orders():

    from_date = request.args.get("from")
    to_date = request.args.get("to")
    payment_mode = request.args.get("paymentMode")

    page = request.args.get("page", 0)
    size = request.args.get("size", 10)
    if not page:
        page = 0
    else:
        page = int(page)
    if not size:
        size = 10
    else:        
        size = int(size)

    data, total = getAllOrders(from_date, to_date, payment_mode, page, size)

    if not data:
        return error_response(
            error_code="NO_ORDERS_FOUND",
            message="No orders found for given filters",
            status=404
        )

    totalPages = (total + size - 1) // size

    return success_response(
        data=data,
        totalElements=total,
        totalPages=totalPages,
        page=page,
        size=size
    )



@app.route("/api/orders/by-date-range", methods=["GET"])
def orders_by_date_range():

    from_date = request.args.get("from")
    to_date = request.args.get("to")

    if not from_date or not to_date:
        return error_response(
            error_code="INVALID_DATE_RANGE",
            message="Both 'from' and 'to' are required",
            status=400
        )

    result = getOrdersByDateRange(from_date, to_date)

    if not result:
        return error_response(
            error_code="NO_DATA",
            message="No orders found for given date range",
            status=404
        )

    return success_response(**result)



@app.route("/api/orders/<int:order_id>", methods=["DELETE"])
def cancel_order(order_id):

    user_id = 1  # replace with auth user later

    success, error = cancelOrder(order_id, user_id)

    if not success:
        if error == "ORDER_NOT_FOUND":
            return error_response(
                error_code="ORDER_NOT_FOUND",
                message=f"No order found with ID: {order_id}",
                status=404
            )
        elif error == "ORDER_ALREADY_CANCELLED":
            return error_response(
                error_code="ORDER_ALREADY_CANCELLED",
                message=f"Order {order_id} is already cancelled",
                status=400
            )
        else:
            return error_response(
                error_code="DATABASE_ERROR",
                message="Error cancelling order",
                status=500
            )

    return success_response(
        message=f"Order {order_id} cancelled. Stock quantities restored."
    )



@app.route("/api/orders/by-payment-mode/<string:mode>", methods=["GET"])
def orders_by_payment_mode(mode: str):

    result = getOrdersByPaymentMode(mode)

    if not result:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error fetching orders",
            status=500
        )

    return success_response(**result)

@app.route("/api/orders/<int:order_id>/invoice", methods=["GET"])
def get_invoice(order_id: int):

    invoice = getInvoice(order_id)

    if not invoice:
        return error_response(
            error_code="INVOICE_NOT_FOUND",
            message=f"No completed order found for ID: {order_id}",
            status=404
        )

    return success_response(invoice=invoice)



# -------------------------------------------------------------------------------------------
#                                   Inventory routes
# -------------------------------------------------------------------------------------------     
# 

from database import getInventoryOverview, getLowStockMedicines, restockMedicine

@app.route("/api/inventory", methods=["GET"])
def get_inventory():

    data = getInventoryOverview()

    if data is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error fetching inventory",
            status=500
        )

    return success_response(data=data)

# get medicines with low stock (threshold = 50)
@app.route("/api/inventory/low-stock", methods=["GET"])
def low_stock():

    threshold = request.args.get("threshold", default=50, type=int)

    result = getLowStockMedicines(threshold)

    if result is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error fetching low stock medicines",
            status=500
        )

    return success_response(**result)


 # update inventory quantity - restock medicine
@app.route("/api/inventory/<int:medicine_id>/restock", methods=["PATCH"])
def restock_medicine(medicine_id: int):

    data = request.get_json()

    additional_qty = data.get("additionalQuantity")
    reason = data.get("reason")

    #  Validation
    if not additional_qty or additional_qty <= 0:
        return error_response(
            error_code="INVALID_QUANTITY",
            message="additionalQuantity must be greater than 0",
            status=400
        )

    if not reason:
        return error_response(
            error_code="MISSING_REASON",
            message="Reason is required for audit",
            status=400
        )

    result, status = restockMedicine(
        medicine_id=medicine_id,
        additional_qty=additional_qty,
        reason=reason
    )

    if status == "NOT_FOUND":
        return error_response(
            error_code="MEDICINE_NOT_FOUND",
            message=f"No medicine found with ID: {medicine_id}",
            status=404
        )

    if status == "error":
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error updating stock",
            status=500
        )

    return success_response(
        message=f"Stock updated for {result['medicineName']}",
        data=result
    )



# -------------------------------------------------------------------------------------------
#                                   Anylasis and Reports routes
# -------------------------------------------------------------------------------------------     
# 

from database import getRevenueReport, getRevenueByPaymentMode, getBestSellingMedicines, getTopCustomer, getExpiredMedicines,getInventoryAudit

@app.route("/api/reports/revenue", methods=["GET"])
def revenue_report():

    from_date = request.args.get("from")
    to_date = request.args.get("to")

    # Validation
    if not from_date or not to_date:
        return error_response(
            error_code="MISSING_PARAMS",
            message="Both 'from' and 'to' dates are required",
            status=400
        )

    result = getRevenueReport(from_date, to_date)

    if result is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error generating revenue report",
            status=500
        )

    return success_response(**result)

@app.route("/api/reports/payment-mode", methods=["GET"])
def revenue_by_payment_mode():

    result = getRevenueByPaymentMode()

    if result is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error generating payment mode report",
            status=500
        )

    return success_response(**result)

# Best selling medicines report
@app.route("/api/reports/bestsellers", methods=["GET"])
def best_sellers():

    limit = request.args.get("limit", default=5, type=int)
    from_date = request.args.get("from")
    to_date = request.args.get("to")

    data = getBestSellingMedicines(limit, from_date, to_date)

    if data is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error generating best sellers report",
            status=500
        )

    return success_response(data=data)

@app.route("/api/reports/customer-with-most-orders", methods=["GET"])
def customer_with_most_orders():

    data = getTopCustomer()

    if data is None:
        return error_response(
            error_code="NO_DATA",
            message="No customer data found",
            status=404
        )

    return success_response(data=data)

@app.route("/api/reports/expired-medicines", methods=["GET"])
def expired_medicines():

    result = getExpiredMedicines()

    if result is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error fetching expired medicines",
            status=500
        )

    return success_response(**result)

@app.route("/api/reports/inventory-audit", methods=["GET"])
def inventory_audit():

    threshold = request.args.get("threshold", default=50, type=int)

    result = getInventoryAudit(threshold)

    if result is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error generating inventory audit report",
            status=500
        )

    return success_response(**result)







# -------------------------------------------------------------------------------------------
#                                   Global Search routes
# -------------------------------------------------------------------------------------------    


from database import globalSearch

# global search across customers, suppliers, medicines and orders - with relevance ranking
@app.route("/api/search", methods=["GET"])
def search():

    query = request.args.get("q")
    search_type = request.args.get("type", default="all")

    if not query:
        return error_response(
            error_code="MISSING_QUERY",
            message="Query parameter 'q' is required",
            status=400
        )

    result = globalSearch(query, search_type)

    if result is None:
        return error_response(
            error_code="DATABASE_ERROR",
            message="Error performing search",
            status=500
        )

    return success_response(**result)

if __name__ == "__main__":
    createTables()
    app.run(debug=True)