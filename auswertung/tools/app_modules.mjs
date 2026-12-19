// Lädt die reinen Module (config, model, pdf-writer, report) der Fangliste-App aus index.html.
import { readFileSync } from 'node:fs';

export function loadApp(indexPath) {
  const html = readFileSync(indexPath, 'utf8');
  const start = html.indexOf('const __m = {};');
  const end = html.indexOf('__m["storage"] = (() => {');
  if (start < 0 || end < 0) throw new Error('Module der App nicht gefunden');
  // Nur Module ohne DOM-Zugriff; Quelle ist die eigene App-Datei aus diesem Repository.
  return new Function(`${html.slice(start, end)}; return __m;`)();
}
