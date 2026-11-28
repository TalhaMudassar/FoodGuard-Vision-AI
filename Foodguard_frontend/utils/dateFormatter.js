/**
 * Utility functions for Pakistan Standard Time (PKT, UTC+5) formatting.
 * Backend timestamps (e.g. from SQLite / FastAPI) are stored in UTC (naive ISO strings like "2026-10-15T18:37:10").
 * This helper ensures naive UTC timestamps are parsed as UTC and displayed in "Asia/Karachi" time.
 */

export function formatPakistanDateTime(dateInput, options = {}) {
  if (!dateInput) return "Recent";
  try {
    let s = String(dateInput).trim();
    // If it's an ISO timestamp without timezone designator (no 'Z' and no +/- offset), append 'Z' so JS treats as UTC
    if (s.includes("T") && !s.endsWith("Z") && !s.slice(10).includes("+") && !s.slice(10).includes("-")) {
      s += "Z";
    }

    const d = new Date(s);
    if (isNaN(d.getTime())) return String(dateInput);

    return d.toLocaleString("en-PK", {
      timeZone: "Asia/Karachi",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: true,
      ...options,
    });
  } catch {
    return String(dateInput);
  }
}

export function formatPakistanDate(dateInput) {
  return formatPakistanDateTime(dateInput, {
    hour: undefined,
    minute: undefined,
    second: undefined,
    hour12: undefined,
  });
}
