// CSV export that is safe to open in Excel, LibreOffice or Google Sheets.
// A cell starting with = + - @ (or a tab / carriage return) would run as a formula there, and some
// cells hold text a candidate's browser sent, so such cells get a leading ' to show as plain text.
const FORMULA_START = /^[=+\-@\t\r]/;

export function csvCell(value) {
  let s = String(value ?? '');
  if (FORMULA_START.test(s)) s = `'${s}`;
  return `"${s.replace(/"/g, '""')}"`;
}

export function toCsv(rows) {
  return rows.map((r) => r.map(csvCell).join(',')).join('\n');
}

export function downloadCsv(fileName, rows) {
  const url = URL.createObjectURL(new Blob([toCsv(rows)], { type: 'text/csv' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = fileName;
  a.click();
  URL.revokeObjectURL(url);
}
