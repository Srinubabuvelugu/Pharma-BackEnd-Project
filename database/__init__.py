from database.schema import createTables


from database.utilis.customerDB import getAllCustomers, getCustomerById, createCustomer, updateCustomer, deleteCustomer, getTopSpenders, getCustomerOrders
from database.utilis.suppliersDB import getSuppliers, getSupplierProfile, createSupplier, updateSupplier, deleteSupplier, getSupplierMedicines
from database.utilis.medicinesDB import getMedicines, getMedicineById, addMedicine, updateMedicine, removeMedicineFromInventory, getMedicinesByCategory, getMedicinesBySupplierId, getMedicinesByPriceRange

from database.utilis.ordersDB import placeOrder , getOrderDetails, getAllOrders, getOrdersByDateRange, cancelOrder,getOrdersByPaymentMode, getInvoice

from database.utilis.inventoryDB import getInventoryOverview, getLowStockMedicines, restockMedicine

from database.utilis.reportsDB import getRevenueReport, getRevenueByPaymentMode, getBestSellingMedicines, getTopCustomer,getExpiredMedicines, getInventoryAudit

from database.utilis.globalSearchDB import globalSearch