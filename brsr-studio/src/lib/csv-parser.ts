/**
 * Robust CSV Parser that ignores "Ghost Rows" (empty Excel rows)
 * and handles comma-escaped strings like "1,200".
 */
export function processBRSRUpload(csvText: string): string[][] {
  const lines = csvText.split(/\r?\n/);
  const validData = lines.filter(line => {
    // Filter out lines that are entirely commas or empty (Ghost Rows)
    return line.trim() !== "" && line.split(',').some(cell => cell.trim() !== "");
  }).map(line => {
    // Handle escaped commas in numeric strings like "1,200" using regex
    // This looks for content within quotes or non-comma sequences
    const matches = line.match(/(".*?"|[^",\s]+)(?=\s*,|\s*$)/g);
    return matches ? matches.map(m => m.replace(/^"|"$/g, '').trim()) : [];
  });

  console.log(`Parsed ${validData.length} valid rows. Ignored empty trailing rows.`);
  return validData;
}
