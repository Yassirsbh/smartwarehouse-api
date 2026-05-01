USE legacy_inventory;

CREATE TABLE IF NOT EXISTS legacy_inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    legacy_sku VARCHAR(50) NOT NULL,
    product_name VARCHAR(255) NOT NULL,
    quantity INT DEFAULT 0,
    warehouse_location VARCHAR(50),
    last_updated VARCHAR(50),
    notes TEXT,
    INDEX idx_legacy_sku (legacy_sku),
    INDEX idx_location (warehouse_location)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO legacy_inventory (legacy_sku, product_name, quantity, warehouse_location, last_updated, notes) VALUES
('LEG-001', 'Industrial Motor 220V', 45, 'A-01-1', '2024-01-15 10:30:00', 'Discontinued model, use with care'),
('LEG-002', 'Copper Wire 2.5mm (spool)', 200, 'B-03-4', '2024-02-20 14:15:00', NULL),
('LEG-003', 'Steel Bolt M10x30', 1500, 'C-07-2', '2024-03-01 09:00:00', NULL),
('LEG-004', 'Hydraulic Pump HP-200', 8, 'A-02-1', '2024-01-28 11:45:00', 'Reorder when below 5'),
('LEG-005', 'Safety Valve SV-50', 320, 'D-01-3', '2024-03-10 16:20:00', NULL),
('LEG-006', 'Gear Assembly GA-12', 12, 'B-05-1', '2024-02-05 08:30:00', 'Legacy part, limited supply'),
('LEG-007', 'Pressure Gauge PG-100', 67, 'C-02-4', '2024-03-15 13:00:00', NULL),
('LEG-008', 'Bearing 6205-2RS', 430, 'D-04-2', '2024-01-10 09:15:00', NULL);
