CREATE TABLE customers (
 id BIGINT PRIMARY KEY AUTO_INCREMENT,
 issuer VARCHAR(200) NOT NULL, subject VARCHAR(200) NOT NULL,
 email VARCHAR(254) NOT NULL, display_name VARCHAR(120) NOT NULL,
 role VARCHAR(16) NOT NULL DEFAULT 'CUSTOMER',
 recipient VARCHAR(120) NOT NULL DEFAULT '', address VARCHAR(500) NOT NULL DEFAULT '',
 CONSTRAINT uk_identity UNIQUE (issuer, subject),
 CONSTRAINT ck_role CHECK (role IN ('CUSTOMER','ADMIN'))
) ENGINE=InnoDB;
CREATE TABLE shop_orders (
 id BIGINT PRIMARY KEY AUTO_INCREMENT, customer_id BIGINT NOT NULL,
 request_key VARCHAR(36) NOT NULL, request_hash VARCHAR(64) NOT NULL,
 status VARCHAR(16) NOT NULL DEFAULT 'PLACED',
 recipient VARCHAR(120) NOT NULL, address VARCHAR(500) NOT NULL,
 total DECIMAL(16,2) NOT NULL, currency VARCHAR(3) NOT NULL,
 created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 CONSTRAINT fk_order_customer FOREIGN KEY (customer_id) REFERENCES customers(id),
 CONSTRAINT uk_checkout UNIQUE (customer_id, request_key),
 CONSTRAINT ck_order_total CHECK (total >= 0),
 CONSTRAINT ck_order_currency CHECK (currency = 'NZD'),
 CONSTRAINT ck_order_state CHECK (status IN ('PLACED','SHIPPED','CANCELLED')),
 INDEX ix_customer_orders (customer_id,id)
) ENGINE=InnoDB;
CREATE TABLE order_lines (
 id BIGINT PRIMARY KEY AUTO_INCREMENT, order_id BIGINT NOT NULL,
 product_id BIGINT NOT NULL, name VARCHAR(120) NOT NULL,
 unit_price DECIMAL(12,2) NOT NULL, quantity INT NOT NULL,
 CONSTRAINT fk_line_order FOREIGN KEY (order_id) REFERENCES shop_orders(id),
 CONSTRAINT fk_line_product FOREIGN KEY (product_id) REFERENCES products(id),
 CONSTRAINT ck_line_price CHECK (unit_price >= 0),
 CONSTRAINT ck_line_quantity CHECK (quantity BETWEEN 1 AND 99)
) ENGINE=InnoDB;
