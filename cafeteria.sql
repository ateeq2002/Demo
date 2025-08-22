-- Create the database
CREATE DATABASE IF NOT EXISTS cafeteria_db;
USE cafeteria_db;

-- Create Student table
CREATE TABLE IF NOT EXISTS Student (
    student_id VARCHAR(50) PRIMARY KEY,
    student_name VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

-- Create Staff table
CREATE TABLE IF NOT EXISTS Staff (
    staff_id VARCHAR(50) PRIMARY KEY,
    staff_name VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

-- Create Item table
CREATE TABLE IF NOT EXISTS Item (
    item_id INT PRIMARY KEY,
    item_name VARCHAR(100) NOT NULL UNIQUE,
    base_price DECIMAL(10,2) NOT NULL
) ENGINE=InnoDB;

-- Create Order table
CREATE TABLE IF NOT EXISTS `Order` (  -- Using backticks for reserved keyword
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id VARCHAR(50),
    staff_id VARCHAR(50),
    order_date DATETIME,
    total DECIMAL(10,2),
    FOREIGN KEY (student_id) REFERENCES Student(student_id) ON DELETE SET NULL,
    FOREIGN KEY (staff_id) REFERENCES Staff(staff_id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Create Order_Item table
CREATE TABLE IF NOT EXISTS Order_Item (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT,
    item_id INT,
    quantity INT NOT NULL,
    price_at_order DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES `Order`(order_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES Item(item_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Create Payment table
CREATE TABLE IF NOT EXISTS Payment (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT,
    payment_mode VARCHAR(50),
    amount_given DECIMAL(10,2) NOT NULL,
    change_amount DECIMAL(10,2) NOT NULL,
    payment_date DATETIME,
    transaction_details TEXT,
    FOREIGN KEY (order_id) REFERENCES `Order`(order_id) ON DELETE CASCADE
) ENGINE=InnoDB;
show tables;