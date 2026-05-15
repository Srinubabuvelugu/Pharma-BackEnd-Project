from database.connection import databaseConfig

CREATE_TABLE_QUERIES = [
    """CREATE TABLE IF NOT EXISTS users (
    user_id       INT           AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(100)  NOT NULL,
    email         VARCHAR(120)  NOT NULL UNIQUE,
    password_hash VARCHAR(255)  NOT NULL,
    role          ENUM('admin','manager','staff') NOT NULL DEFAULT 'staff',
    is_active     TINYINT(1)    NOT NULL DEFAULT 1,
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
                                ON UPDATE CURRENT_TIMESTAMP
);""",
 
"""CREATE TABLE IF NOT EXISTS customers (
    customer_id   INT           AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(100)  NOT NULL,
    email         VARCHAR(120)  UNIQUE,
    phone         VARCHAR(20)   NOT NULL UNIQUE,
    address       TEXT,
    city          VARCHAR(60),
    state         VARCHAR(60),
    pincode       VARCHAR(10),
    gstin         VARCHAR(20),
    is_active     TINYINT(1)    NOT NULL DEFAULT 1,
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
                                ON UPDATE CURRENT_TIMESTAMP
);""",

"""CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id   INT           AUTO_INCREMENT PRIMARY KEY,
    company_name  VARCHAR(150)  NOT NULL,
    contact_name  VARCHAR(100),
    email         VARCHAR(120)  UNIQUE,
    phone         VARCHAR(20)   NOT NULL UNIQUE,
    address       TEXT,
    city          VARCHAR(60),
    state         VARCHAR(60),
    pincode       VARCHAR(10),
    gstin         VARCHAR(20),
    drug_license  VARCHAR(50),
    is_active     TINYINT(1)    NOT NULL DEFAULT 1,
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
                                ON UPDATE CURRENT_TIMESTAMP
);""",
"""
CREATE TABLE IF NOT EXISTS categories (
    category_id   INT           AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100)  NOT NULL UNIQUE,
    description   TEXT,
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
);""",

"""CREATE TABLE IF NOT EXISTS medicines (
    medicine_id    INT            AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(150)   NOT NULL,
    generic_name   VARCHAR(150),
    category_id    INT,
    supplier_id    INT,
    batch_number   VARCHAR(50)    NOT NULL,
    barcode        VARCHAR(50)    UNIQUE,
    hsn_code       VARCHAR(20),
    unit           ENUM('tablet','capsule','syrup','injection','cream','drops','other')
                                  NOT NULL DEFAULT 'tablet',
    pack_size      INT            NOT NULL DEFAULT 1,     -- units per pack
    mrp            DECIMAL(10,2)  NOT NULL,
    purchase_price DECIMAL(10,2)  NOT NULL,
    sale_price     DECIMAL(10,2)  NOT NULL,
    gst_percent    DECIMAL(5,2)   NOT NULL DEFAULT 0.00,
    manufacture_date DATE,
    expiry_date    DATE           NOT NULL,
    requires_prescription TINYINT(1) NOT NULL DEFAULT 0,
    is_active      TINYINT(1)    NOT NULL DEFAULT 1,
    created_at     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
                                 ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_med_category  FOREIGN KEY (category_id)
        REFERENCES categories(category_id) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_med_supplier  FOREIGN KEY (supplier_id)
        REFERENCES suppliers(supplier_id) ON DELETE SET NULL ON UPDATE CASCADE
);""",
"""CREATE TABLE IF NOT EXISTS inventory (
    inventory_id  INT  AUTO_INCREMENT PRIMARY KEY,
    medicine_id   INT  NOT NULL UNIQUE,
    quantity      INT  NOT NULL DEFAULT 0,
    reorder_level INT  NOT NULL DEFAULT 10,
    reorder_qty   INT  NOT NULL DEFAULT 50,
    last_updated  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                           ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_inv_medicine FOREIGN KEY (medicine_id)
        REFERENCES medicines(medicine_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);""",
"""CREATE TABLE IF NOT EXISTS inventory_transactions (
    txn_id       INT  AUTO_INCREMENT PRIMARY KEY,
    medicine_id  INT  NOT NULL,
    txn_type     ENUM('purchase','sale','return_in',
                      'return_out','adjustment','damage') NOT NULL,
    quantity     INT      NOT NULL,   -- +ve = stock in, -ve = stock out
    reference_id INT,                 -- order_id or po_id
    notes        TEXT,
    performed_by INT,                 -- user_id
    created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_txn_medicine FOREIGN KEY (medicine_id)
        REFERENCES medicines(medicine_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_txn_user FOREIGN KEY (performed_by)
        REFERENCES users(user_id)
        ON DELETE SET NULL ON UPDATE CASCADE
);""",
"""CREATE TABLE IF NOT EXISTS orders (
    order_id        INT            AUTO_INCREMENT PRIMARY KEY,
    customer_id     INT,
    user_id         INT            NOT NULL,
    order_date      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status          ENUM('pending','confirmed','dispatched',
                         'delivered','cancelled') NOT NULL DEFAULT 'pending',
    payment_method  ENUM('cash','card','upi','credit') NOT NULL DEFAULT 'cash',
    payment_status  ENUM('pending','paid','partial','refunded') NOT NULL DEFAULT 'pending',
    subtotal        DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    discount        DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    gst_amount      DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    total_amount    DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    notes           TEXT,
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP
                                   ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_order_customer FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_order_user FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);""",
"""CREATE TABLE IF NOT EXISTS order_items (
    item_id      INT            AUTO_INCREMENT PRIMARY KEY,
    order_id     INT            NOT NULL,
    medicine_id  INT            NOT NULL,
    quantity     INT            NOT NULL,
    unit_price   DECIMAL(10,2)  NOT NULL,
    gst_percent  DECIMAL(5,2)   NOT NULL DEFAULT 0.00,
    gst_amount   DECIMAL(10,2)  NOT NULL DEFAULT 0.00,
    discount     DECIMAL(10,2)  NOT NULL DEFAULT 0.00,
    total_price  DECIMAL(10,2)  NOT NULL,
    CONSTRAINT fk_item_order FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_item_medicine FOREIGN KEY (medicine_id)
        REFERENCES medicines(medicine_id)
        ON DELETE RESTRICT ON UPDATE CASCADE   -- MEDICINE_IN_ORDER at DB level
);""",
"""CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id         INT            AUTO_INCREMENT PRIMARY KEY,
    supplier_id   INT            NOT NULL,
    user_id       INT            NOT NULL,
    po_date       DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status        ENUM('draft','sent','received','partial','cancelled')
                                 NOT NULL DEFAULT 'draft',
    subtotal      DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    gst_amount    DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    total_amount  DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    notes         TEXT,
    created_at    DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP
                                 ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_po_supplier FOREIGN KEY (supplier_id)
        REFERENCES suppliers(supplier_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_po_user FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);""",
"""CREATE TABLE IF NOT EXISTS purchase_order_items (
    po_item_id   INT            AUTO_INCREMENT PRIMARY KEY,
    po_id        INT            NOT NULL,
    medicine_id  INT            NOT NULL,
    quantity     INT            NOT NULL,
    unit_price   DECIMAL(10,2)  NOT NULL,
    gst_percent  DECIMAL(5,2)   NOT NULL DEFAULT 0.00,
    gst_amount   DECIMAL(10,2)  NOT NULL DEFAULT 0.00,
    total_price  DECIMAL(10,2)  NOT NULL,
    received_qty INT            NOT NULL DEFAULT 0,
    CONSTRAINT fk_poi_po FOREIGN KEY (po_id)
        REFERENCES purchase_orders(po_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_poi_medicine FOREIGN KEY (medicine_id)
        REFERENCES medicines(medicine_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);"""
]

def createTables():
    connection = databaseConfig()
    cursor = connection.cursor()

    for query in CREATE_TABLE_QUERIES:
        cursor.execute(query)

    connection.commit()
    cursor.close()
    connection.close()
