-- Autonomous Financial Audit & Reconciliation Agent
-- Fictional training data only. SQLite-compatible.
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS reconciliation_matches;
DROP TABLE IF EXISTS audit_exceptions;
DROP TABLE IF EXISTS accounting_entries;
DROP TABLE IF EXISTS bank_transactions;
DROP TABLE IF EXISTS invoices;
DROP TABLE IF EXISTS vendors;

CREATE TABLE vendors (
  vendor_id INTEGER PRIMARY KEY AUTOINCREMENT,
  vendor_name TEXT NOT NULL UNIQUE,
  normalized_name TEXT NOT NULL
);

CREATE TABLE invoices (
  invoice_id TEXT PRIMARY KEY,
  vendor_id INTEGER NOT NULL REFERENCES vendors(vendor_id),
  invoice_date TEXT NOT NULL,
  taxable_value REAL NOT NULL,
  cgst REAL NOT NULL,
  sgst REAL NOT NULL,
  total_amount REAL NOT NULL,
  currency TEXT NOT NULL DEFAULT 'INR',
  source_file TEXT NOT NULL DEFAULT '03_Synthetic_Vendor_Invoices.pdf'
);

CREATE TABLE bank_transactions (
  transaction_id TEXT PRIMARY KEY,
  transaction_date TEXT NOT NULL,
  mode TEXT NOT NULL,
  description TEXT NOT NULL,
  invoice_reference TEXT,
  direction TEXT NOT NULL CHECK(direction IN ('DR','CR')),
  amount REAL NOT NULL CHECK(amount >= 0),
  bank_reference TEXT UNIQUE,
  source_file TEXT NOT NULL DEFAULT '02_Synthetic_Bank_Statement.pdf'
);

CREATE TABLE accounting_entries (
  entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
  invoice_id TEXT REFERENCES invoices(invoice_id),
  vendor_name TEXT NOT NULL,
  booked_total REAL NOT NULL,
  booked_tax REAL NOT NULL,
  entry_date TEXT NOT NULL
);

CREATE TABLE reconciliation_matches (
  match_id INTEGER PRIMARY KEY AUTOINCREMENT,
  transaction_id TEXT REFERENCES bank_transactions(transaction_id),
  invoice_id TEXT REFERENCES invoices(invoice_id),
  matched_amount REAL NOT NULL,
  match_type TEXT NOT NULL,
  confidence REAL NOT NULL,
  rationale TEXT NOT NULL
);

CREATE TABLE audit_exceptions (
  exception_id INTEGER PRIMARY KEY AUTOINCREMENT,
  exception_type TEXT NOT NULL,
  severity TEXT NOT NULL,
  related_transaction_id TEXT,
  related_invoice_id TEXT,
  amount REAL,
  explanation TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE INDEX idx_invoice_vendor_date ON invoices(vendor_id, invoice_date);
CREATE INDEX idx_bank_invoice_ref ON bank_transactions(invoice_reference);
CREATE INDEX idx_bank_date ON bank_transactions(transaction_date);
CREATE INDEX idx_accounting_invoice ON accounting_entries(invoice_id);

INSERT INTO vendors(vendor_name, normalized_name) VALUES
('ACME OFFICE SYSTEMS','ACME OFFICE SYSTEMS'),
('PAPER & PENS CO','PAPER PENS CO'),
('TECHNOVA SERVICES','TECHNOVA SERVICES'),
('METRO FACILITIES','METRO FACILITIES'),
('NORTHSTAR LOGISTICS','NORTHSTAR LOGISTICS'),
('BRIGHT CLOUD HOSTING','BRIGHT CLOUD HOSTING'),
('PIXELWORKS DESIGN','PIXELWORKS DESIGN'),
('UNKNOWN CONSULTING','UNKNOWN CONSULTING');

INSERT INTO invoices VALUES
('INV-101',1,'2026-04-01',100000,9000,9000,118000,'INR','03_Synthetic_Vendor_Invoices.pdf'),
('INV-102',2,'2026-04-02',20000,1800,1800,23600,'INR','03_Synthetic_Vendor_Invoices.pdf'),
('INV-103',3,'2026-04-04',100000,9000,9000,118000,'INR','03_Synthetic_Vendor_Invoices.pdf'),
('INV-104',4,'2026-04-08',40000,3600,3600,47200,'INR','03_Synthetic_Vendor_Invoices.pdf'),
('INV-105',5,'2026-04-19',30000,2700,2700,35400,'INR','03_Synthetic_Vendor_Invoices.pdf'),
('INV-106',6,'2026-04-19',50000,4500,4500,59000,'INR','03_Synthetic_Vendor_Invoices.pdf'),
('INV-107',7,'2026-04-21',25000,2250,2250,29500,'INR','03_Synthetic_Vendor_Invoices.pdf');

INSERT INTO bank_transactions VALUES
('TXN-001','2026-04-02','NEFT','ACME OFFICE SYSTEMS','INV-101','DR',118000,'N101','02_Synthetic_Bank_Statement.pdf'),
('TXN-002','2026-04-03','UPI','PAPER & PENS CO','INV-102','DR',23600,'U202','02_Synthetic_Bank_Statement.pdf'),
('TXN-003','2026-04-03','UPI','PAPER & PENS CO','INV-102','DR',23600,'U203','02_Synthetic_Bank_Statement.pdf'),
('TXN-004','2026-04-05','NEFT','CLIENT RECEIPT - ORBIT','ORBIT-APR','CR',59000,'C405','02_Synthetic_Bank_Statement.pdf'),
('TXN-005','2026-04-07','NEFT','TECHNOVA SERVICES','INV-103','DR',59000,'N407','02_Synthetic_Bank_Statement.pdf'),
('TXN-006','2026-04-09','NEFT','GST PAYMENT','GST-APR','DR',18000,'G409','02_Synthetic_Bank_Statement.pdf'),
('TXN-007','2026-04-10','NEFT','METRO FACILITIES','INV-104','DR',47200,'N410','02_Synthetic_Bank_Statement.pdf'),
('TXN-008','2026-04-12','NEFT','UNKNOWN CONSULTING','NO-REF','DR',35400,'N412','02_Synthetic_Bank_Statement.pdf'),
('TXN-009','2026-04-15','BANK CHG','BANK SERVICE CHARGE','CHG-APR','DR',590,'B415','02_Synthetic_Bank_Statement.pdf'),
('TXN-010','2026-04-18','NEFT','ACME OFFICE SYSTEMS','INV-101','DR',118000,'N418','02_Synthetic_Bank_Statement.pdf'),
('TXN-011','2026-04-20','NEFT','BRIGHT CLOUD HOSTING','INV-106','DR',59000,'N420','02_Synthetic_Bank_Statement.pdf'),
('TXN-012','2026-04-22','NEFT','NORTHSTAR LOGISTICS','INV-105','DR',35400,'N422','02_Synthetic_Bank_Statement.pdf');

INSERT INTO accounting_entries(invoice_id,vendor_name,booked_total,booked_tax,entry_date) VALUES
('INV-101','ACME OFFICE SYSTEMS',118000,18000,'2026-04-02'),
('INV-102','PAPER & PENS CO',23600,3600,'2026-04-03'),
('INV-103','TECHNOVA SERVICES',118000,18000,'2026-04-07'),
('INV-104','METRO FACILITIES',47200,7200,'2026-04-10'),
('INV-105','NORTHSTAR LOGISTICS',35400,5400,'2026-04-22'),
('INV-106','BRIGHT CLOUD HOSTING',59000,8000,'2026-04-20'),
('INV-107','PIXELWORKS DESIGN',29500,4500,'2026-04-21');

-- Useful starter query: potential repeated payments against the same invoice reference.
SELECT invoice_reference, COUNT(*) AS payment_count, SUM(amount) AS total_paid
FROM bank_transactions
WHERE direction='DR' AND invoice_reference LIKE 'INV-%'
GROUP BY invoice_reference
HAVING COUNT(*) > 1;

-- Useful starter query: invoice tax vs accounting tax.
SELECT i.invoice_id, (i.cgst + i.sgst) AS invoice_tax,
       a.booked_tax, (i.cgst + i.sgst - a.booked_tax) AS tax_difference
FROM invoices i
JOIN accounting_entries a ON a.invoice_id = i.invoice_id
WHERE ABS((i.cgst + i.sgst) - a.booked_tax) > 0.01;
