export function downloadBlob(filename: string, blob: Blob): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

const esc = (v: string | number): string => `"${String(v).replace(/"/g, '""')}"`;

export function downloadCsv(filename: string, header: string[], rows: (string | number)[][]): void {
  const text = [header, ...rows].map((r) => r.map(esc).join(",")).join("\r\n");
  downloadBlob(filename, new Blob([text], { type: "text/csv;charset=utf-8" }));
}

// Minimal single-page text PDF (no dependency). Sample export only.
export function downloadSamplePdf(filename: string, title: string, lines: string[]): void {
  const clean = (s: string) => s.replace(/[^\x20-\x7e]/g, "?").replace(/([()\\])/g, "\\$1");
  const content = [
    "BT /F1 16 Tf 50 790 Td (" + clean(title) + ") Tj ET",
    "BT /F1 9 Tf 50 770 Td (DEMO DATA - sample export, not a real audit report) Tj ET",
    ...lines.slice(0, 48).map((l, i) => `BT /F1 10 Tf 50 ${745 - i * 14} Td (${clean(l)}) Tj ET`),
  ].join("\n");
  const objs = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
    `<< /Length ${content.length} >>\nstream\n${content}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets: number[] = [];
  objs.forEach((o, i) => {
    offsets.push(pdf.length);
    pdf += `${i + 1} 0 obj\n${o}\nendobj\n`;
  });
  const xref = pdf.length;
  pdf += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`;
  offsets.forEach((o) => (pdf += `${String(o).padStart(10, "0")} 00000 n \n`));
  pdf += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
  downloadBlob(filename, new Blob([pdf], { type: "application/pdf" }));
}
