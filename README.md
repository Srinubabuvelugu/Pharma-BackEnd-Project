## Database Requirements

mysql> use pharma_db;
Reading table information for completion of table and column names
You can turn off this feature to get a quicker startup with -A

Database changed
mysql> show tables;
+------------------------+
| Tables_in_pharma_db    |
+------------------------+
| categories             |
| customers              |
| inventory              |
| inventory_transactions |
| medicines              |
| order_items            |
| orders                 |
| purchase_order_items   |
| purchase_orders        |
| suppliers              |
| users                  |
+------------------------+
11 rows in set (0.002 sec)

mysql> desc categories;
+-------------+--------------+------+-----+-------------------+-------------------+
| Field       | Type         | Null | Key | Default           | Extra             |
+-------------+--------------+------+-----+-------------------+-------------------+
| category_id | int          | NO   | PRI | NULL              | auto_increment    |
| name        | varchar(100) | NO   | UNI | NULL              |                   |
| description | text         | YES  |     | NULL              |                   |
| created_at  | datetime     | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED |
+-------------+--------------+------+-----+-------------------+-------------------+
4 rows in set (0.002 sec)

mysql> desc customers;
+-------------+--------------+------+-----+-------------------+-----------------------------------------------+
| Field       | Type         | Null | Key | Default           | Extra                                         |
+-------------+--------------+------+-----+-------------------+-----------------------------------------------+
| customer_id | int          | NO   | PRI | NULL              | auto_increment                                |
| full_name   | varchar(100) | NO   |     | NULL              |                                               |
| email       | varchar(120) | YES  | UNI | NULL              |                                               |
| phone       | varchar(20)  | NO   | UNI | NULL              |                                               |
| address     | text         | YES  |     | NULL              |                                               |
| city        | varchar(60)  | YES  |     | NULL              |                                               |
| state       | varchar(60)  | YES  |     | NULL              |                                               |
| pincode     | varchar(10)  | YES  |     | NULL              |                                               |
| gstin       | varchar(20)  | YES  |     | NULL              |                                               |
| is_active   | tinyint(1)   | NO   |     | 1                 |                                               |
| created_at  | datetime     | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED                             |
| updated_at  | datetime     | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED on update CURRENT_TIMESTAMP |
+-------------+--------------+------+-----+-------------------+-----------------------------------------------+
12 rows in set (0.002 sec)

mysql> desc users;
+---------------+---------------------------------+------+-----+-------------------+-----------------------------------------------+
| Field         | Type                            | Null | Key | Default           | Extra                                         |
+---------------+---------------------------------+------+-----+-------------------+-----------------------------------------------+
| user_id       | int                             | NO   | PRI | NULL              | auto_increment                                |
| full_name     | varchar(100)                    | NO   |     | NULL              |                                               |
| email         | varchar(120)                    | NO   | UNI | NULL              |                                               |
| password_hash | varchar(255)                    | NO   |     | NULL              |                                               |
| role          | enum('admin','manager','staff') | NO   |     | staff             |                                               |
| is_active     | tinyint(1)                      | NO   |     | 1                 |                                               |
| created_at    | datetime                        | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED                             |
| updated_at    | datetime                        | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED on update CURRENT_TIMESTAMP |
+---------------+---------------------------------+------+-----+-------------------+-----------------------------------------------+
8 rows in set (0.002 sec)

mysql> desc suppliers;
+--------------+--------------+------+-----+-------------------+-----------------------------------------------+
| Field        | Type         | Null | Key | Default           | Extra                                         |
+--------------+--------------+------+-----+-------------------+-----------------------------------------------+
| supplier_id  | int          | NO   | PRI | NULL              | auto_increment                                |
| company_name | varchar(150) | NO   |     | NULL              |                                               |
| contact_name | varchar(100) | YES  |     | NULL              |                                               |
| email        | varchar(120) | YES  | UNI | NULL              |                                               |
| phone        | varchar(20)  | NO   | UNI | NULL              |                                               |
| address      | text         | YES  |     | NULL              |                                               |
| city         | varchar(60)  | YES  |     | NULL              |                                               |
| state        | varchar(60)  | YES  |     | NULL              |                                               |
| pincode      | varchar(10)  | YES  |     | NULL              |                                               |
| gstin        | varchar(20)  | YES  |     | NULL              |                                               |
| drug_license | varchar(50)  | YES  |     | NULL              |                                               |
| is_active    | tinyint(1)   | NO   |     | 1                 |                                               |
| created_at   | datetime     | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED                             |
| updated_at   | datetime     | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED on update CURRENT_TIMESTAMP |
+--------------+--------------+------+-----+-------------------+-----------------------------------------------+
14 rows in set (0.002 sec)

mysql> desc medicines;
+-----------------------+----------------------------------------------------------------------+------+-----+-------------------+-----------------------------------------------+
| Field                 | Type                                                                 | Null | Key | Default           | Extra                                         |
+-----------------------+----------------------------------------------------------------------+------+-----+-------------------+-----------------------------------------------+
| medicine_id           | int                                                                  | NO   | PRI | NULL              | auto_increment                                |
| name                  | varchar(150)                                                         | NO   |     | NULL              |                                               |
| generic_name          | varchar(150)                                                         | YES  |     | NULL              |                                               |
| category_id           | int                                                                  | YES  | MUL | NULL              |                                               |
| supplier_id           | int                                                                  | YES  | MUL | NULL              |                                               |
| batch_number          | varchar(50)                                                          | NO   |     | NULL              |                                               |
| barcode               | varchar(50)                                                          | YES  | UNI | NULL              |                                               |
| hsn_code              | varchar(20)                                                          | YES  |     | NULL              |                                               |
| unit                  | enum('tablet','capsule','syrup','injection','cream','drops','other') | NO   |     | tablet            |                                               |
| pack_size             | int                                                                  | NO   |     | 1                 |                                               |
| mrp                   | decimal(10,2)                                                        | NO   |     | NULL              |                                               |
| purchase_price        | decimal(10,2)                                                        | NO   |     | NULL              |                                               |
| sale_price            | decimal(10,2)                                                        | NO   |     | NULL              |                                               |
| gst_percent           | decimal(5,2)                                                         | NO   |     | 0.00              |                                               |
| manufacture_date      | date                                                                 | YES  |     | NULL              |                                               |
| expiry_date           | date                                                                 | NO   |     | NULL              |                                               |
| requires_prescription | tinyint(1)                                                           | NO   |     | 0                 |                                               |
| is_active             | tinyint(1)                                                           | NO   |     | 1                 |                                               |
| created_at            | datetime                                                             | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED                             |
| updated_at            | datetime                                                             | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED on update CURRENT_TIMESTAMP |
+-----------------------+----------------------------------------------------------------------+------+-----+-------------------+-----------------------------------------------+
20 rows in set (0.001 sec)

mysql> desc orders;
+----------------+------------------------------------------------------------------+------+-----+-------------------+-----------------------------------------------+
| Field          | Type                                                             | Null | Key | Default           | Extra                                         |
+----------------+------------------------------------------------------------------+------+-----+-------------------+-----------------------------------------------+
| order_id       | int                                                              | NO   | PRI | NULL              | auto_increment                                |
| customer_id    | int                                                              | YES  | MUL | NULL              |                                               |
| user_id        | int                                                              | NO   | MUL | NULL              |                                               |
| order_date     | datetime                                                         | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED                             |
| status         | enum('pending','confirmed','dispatched','delivered','cancelled') | NO   |     | pending           |                                               |
| payment_method | enum('cash','card','upi','credit')                               | NO   |     | cash              |                                               |
| payment_status | enum('pending','paid','partial','refunded')                      | NO   |     | pending           |                                               |
| subtotal       | decimal(12,2)                                                    | NO   |     | 0.00              |                                               |
| discount       | decimal(12,2)                                                    | NO   |     | 0.00              |                                               |
| gst_amount     | decimal(12,2)                                                    | NO   |     | 0.00              |                                               |
| total_amount   | decimal(12,2)                                                    | NO   |     | 0.00              |                                               |
| notes          | text                                                             | YES  |     | NULL              |                                               |
| created_at     | datetime                                                         | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED                             |
| updated_at     | datetime                                                         | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED on update CURRENT_TIMESTAMP |
+----------------+------------------------------------------------------------------+------+-----+-------------------+-----------------------------------------------+
14 rows in set (0.002 sec)

mysql> desc desc order_items
    -> ;
ERROR 1064 (42000): You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near 'desc order_items' at line 1
mysql> desc order_items;
+-------------+---------------+------+-----+---------+----------------+
| Field       | Type          | Null | Key | Default | Extra          |
+-------------+---------------+------+-----+---------+----------------+
| item_id     | int           | NO   | PRI | NULL    | auto_increment |
| order_id    | int           | NO   | MUL | NULL    |                |
| medicine_id | int           | NO   | MUL | NULL    |                |
| quantity    | int           | NO   |     | NULL    |                |
| unit_price  | decimal(10,2) | NO   |     | NULL    |                |
| gst_percent | decimal(5,2)  | NO   |     | 0.00    |                |
| gst_amount  | decimal(10,2) | NO   |     | 0.00    |                |
| discount    | decimal(10,2) | NO   |     | 0.00    |                |
| total_price | decimal(10,2) | NO   |     | NULL    |                |
+-------------+---------------+------+-----+---------+----------------+
9 rows in set (0.002 sec)

mysql> desc inventory;
+---------------+----------+------+-----+-------------------+-----------------------------------------------+
| Field         | Type     | Null | Key | Default           | Extra                                         |
+---------------+----------+------+-----+-------------------+-----------------------------------------------+
| inventory_id  | int      | NO   | PRI | NULL              | auto_increment                                |
| medicine_id   | int      | NO   | UNI | NULL              |                                               |
| quantity      | int      | NO   |     | 0                 |                                               |
| reorder_level | int      | NO   |     | 10                |                                               |
| reorder_qty   | int      | NO   |     | 50                |                                               |
| last_updated  | datetime | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED on update CURRENT_TIMESTAMP |
+---------------+----------+------+-----+-------------------+-----------------------------------------------+
6 rows in set (0.002 sec)

mysql> 