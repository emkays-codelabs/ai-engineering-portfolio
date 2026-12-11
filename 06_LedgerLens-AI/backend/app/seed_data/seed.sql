-- LedgerLens AI — PostgreSQL seed (ported from material/04_database_schema_and_seed.sql)
-- Fictional training data only. Values are identical to the starter seed; only the
-- types, provenance keys and the bank_statements header row are new.
-- txn_category is left NULL on purpose: categorization is performed by the pipeline.

INSERT INTO vendors (vendor_name, normalized_name) VALUES
('ACME OFFICE SYSTEMS','ACME OFFICE SYSTEMS'),
('PAPER & PENS CO','PAPER PENS CO'),
('TECHNOVA SERVICES','TECHNOVA SERVICES'),
('METRO FACILITIES','METRO FACILITIES'),
('NORTHSTAR LOGISTICS','NORTHSTAR LOGISTICS'),
('BRIGHT CLOUD HOSTING','BRIGHT CLOUD HOSTING'),
('PIXELWORKS DESIGN','PIXELWORKS DESIGN'),
('UNKNOWN CONSULTING','UNKNOWN CONSULTING');

INSERT INTO invoices
  (invoice_id, vendor_id, invoice_date, taxable_value, cgst, sgst, total_amount, currency, source_file, source_page, source_record_key) VALUES
('INV-101',1,'2026-04-01',100000.00,9000.00,9000.00,118000.00,'INR','03_Synthetic_Vendor_Invoices.pdf',1,'INV:INV-101'),
('INV-102',2,'2026-04-02', 20000.00,1800.00,1800.00, 23600.00,'INR','03_Synthetic_Vendor_Invoices.pdf',2,'INV:INV-102'),
('INV-103',3,'2026-04-04',100000.00,9000.00,9000.00,118000.00,'INR','03_Synthetic_Vendor_Invoices.pdf',3,'INV:INV-103'),
('INV-104',4,'2026-04-08', 40000.00,3600.00,3600.00, 47200.00,'INR','03_Synthetic_Vendor_Invoices.pdf',4,'INV:INV-104'),
('INV-105',5,'2026-04-19', 30000.00,2700.00,2700.00, 35400.00,'INR','03_Synthetic_Vendor_Invoices.pdf',5,'INV:INV-105'),
('INV-106',6,'2026-04-19', 50000.00,4500.00,4500.00, 59000.00,'INR','03_Synthetic_Vendor_Invoices.pdf',6,'INV:INV-106'),
('INV-107',7,'2026-04-21', 25000.00,2250.00,2250.00, 29500.00,'INR','03_Synthetic_Vendor_Invoices.pdf',7,'INV:INV-107');

INSERT INTO bank_statements (account_ref, period_start, period_end, opening_balance, closing_balance) VALUES
('XXXX-TRAINING-0042','2026-04-01','2026-04-30',500000.00,21210.00);

INSERT INTO bank_transactions
  (transaction_id, statement_id, transaction_date, mode, description, invoice_reference, direction, amount, bank_reference, source_file, source_page, source_record_key) VALUES
('TXN-001',1,'2026-04-02','NEFT','ACME OFFICE SYSTEMS','INV-101','DR',118000.00,'N101','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-001:N101'),
('TXN-002',1,'2026-04-03','UPI','PAPER & PENS CO','INV-102','DR',23600.00,'U202','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-002:U202'),
('TXN-003',1,'2026-04-03','UPI','PAPER & PENS CO','INV-102','DR',23600.00,'U203','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-003:U203'),
('TXN-004',1,'2026-04-05','NEFT','CLIENT RECEIPT - ORBIT','ORBIT-APR','CR',59000.00,'C405','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-004:C405'),
('TXN-005',1,'2026-04-07','NEFT','TECHNOVA SERVICES','INV-103','DR',59000.00,'N407','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-005:N407'),
('TXN-006',1,'2026-04-09','NEFT','GST PAYMENT','GST-APR','DR',18000.00,'G409','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-006:G409'),
('TXN-007',1,'2026-04-10','NEFT','METRO FACILITIES','INV-104','DR',47200.00,'N410','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-007:N410'),
('TXN-008',1,'2026-04-12','NEFT','UNKNOWN CONSULTING','NO-REF','DR',35400.00,'N412','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-008:N412'),
('TXN-009',1,'2026-04-15','BANK CHG','BANK SERVICE CHARGE','CHG-APR','DR',590.00,'B415','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-009:B415'),
('TXN-010',1,'2026-04-18','NEFT','ACME OFFICE SYSTEMS','INV-101','DR',118000.00,'N418','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-010:N418'),
('TXN-011',1,'2026-04-20','NEFT','BRIGHT CLOUD HOSTING','INV-106','DR',59000.00,'N420','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-011:N420'),
('TXN-012',1,'2026-04-22','NEFT','NORTHSTAR LOGISTICS','INV-105','DR',35400.00,'N422','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-012:N422');

INSERT INTO accounting_entries (invoice_id, vendor_name, booked_total, booked_tax, entry_date, source_record_key) VALUES
('INV-101','ACME OFFICE SYSTEMS',118000.00,18000.00,'2026-04-02','ACC:INV-101:2026-04-02'),
('INV-102','PAPER & PENS CO',      23600.00, 3600.00,'2026-04-03','ACC:INV-102:2026-04-03'),
('INV-103','TECHNOVA SERVICES',   118000.00,18000.00,'2026-04-07','ACC:INV-103:2026-04-07'),
('INV-104','METRO FACILITIES',     47200.00, 7200.00,'2026-04-10','ACC:INV-104:2026-04-10'),
('INV-105','NORTHSTAR LOGISTICS',  35400.00, 5400.00,'2026-04-22','ACC:INV-105:2026-04-22'),
('INV-106','BRIGHT CLOUD HOSTING', 59000.00, 8000.00,'2026-04-20','ACC:INV-106:2026-04-20'),
('INV-107','PIXELWORKS DESIGN',    29500.00, 4500.00,'2026-04-21','ACC:INV-107:2026-04-21');

