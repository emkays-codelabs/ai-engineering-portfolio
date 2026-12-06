import type { Invoice } from "../types";

const S = "03_Synthetic_Vendor_Invoices.pdf";

// Source: material/04_database_schema_and_seed.sql; matched, outstanding and variance follow the
// expected values in docs/LLD.md section 14.3. All values are precomputed strings.
export const invoices: Invoice[] = [
  { id: "INV-101", vendor: "ACME OFFICE SYSTEMS", date: "2026-04-01", taxable: "100000.00", cgst: "9000.00", sgst: "9000.00", total: "118000.00", matched: "236000.00", outstanding: "0.00", bookedTax: "18000.00", taxVariance: "0.00", state: "OVERPAID", sourceFile: S },
  { id: "INV-102", vendor: "PAPER & PENS CO", date: "2026-04-02", taxable: "20000.00", cgst: "1800.00", sgst: "1800.00", total: "23600.00", matched: "47200.00", outstanding: "0.00", bookedTax: "3600.00", taxVariance: "0.00", state: "OVERPAID", sourceFile: S },
  { id: "INV-103", vendor: "TECHNOVA SERVICES", date: "2026-04-04", taxable: "100000.00", cgst: "9000.00", sgst: "9000.00", total: "118000.00", matched: "59000.00", outstanding: "59000.00", bookedTax: "18000.00", taxVariance: "0.00", state: "PARTIAL", sourceFile: S },
  { id: "INV-104", vendor: "METRO FACILITIES", date: "2026-04-08", taxable: "40000.00", cgst: "3600.00", sgst: "3600.00", total: "47200.00", matched: "47200.00", outstanding: "0.00", bookedTax: "7200.00", taxVariance: "0.00", state: "SETTLED", sourceFile: S },
  { id: "INV-105", vendor: "NORTHSTAR LOGISTICS", date: "2026-04-19", taxable: "30000.00", cgst: "2700.00", sgst: "2700.00", total: "35400.00", matched: "35400.00", outstanding: "0.00", bookedTax: "5400.00", taxVariance: "0.00", state: "SETTLED", sourceFile: S },
  { id: "INV-106", vendor: "BRIGHT CLOUD HOSTING", date: "2026-04-19", taxable: "50000.00", cgst: "4500.00", sgst: "4500.00", total: "59000.00", matched: "59000.00", outstanding: "0.00", bookedTax: "8000.00", taxVariance: "1000.00", state: "SETTLED", sourceFile: S },
  { id: "INV-107", vendor: "PIXELWORKS DESIGN", date: "2026-04-21", taxable: "25000.00", cgst: "2250.00", sgst: "2250.00", total: "29500.00", matched: "0.00", outstanding: "29500.00", bookedTax: "4500.00", taxVariance: "0.00", state: "UNPAID", sourceFile: S },
];
