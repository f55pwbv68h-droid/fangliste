// Erzeugt fiktive Fanglisten einer ganzen Saison (für den Beispielbericht).
// Aufruf: node tools/make_sample_season.mjs <index.html> <zielordner> [anzahl=40] [startwert=20271]
// Alle Namen und Fänge sind frei erfunden (gleicher Startwert → gleiche Listen).
import { writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { loadApp } from './app_modules.mjs';

const [, , indexPath, outDir, countArg, seedArg] = process.argv;
if (!indexPath || !outDir) {
  console.error('Aufruf: node tools/make_sample_season.mjs <index.html> <zielordner> [anzahl]');
  process.exit(2);
}
const { report: { buildPdf }, config: { YEAR } } = loadApp(indexPath);
const COUNT = Number(countArg || 40);

let seed = Number(seedArg || 20271);
const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
const pick = (weights) => {
  const total = Object.values(weights).reduce((a, b) => a + b, 0);
  let r = rnd() * total;
  for (const [k, w] of Object.entries(weights)) { r -= w; if (r <= 0) return k; }
  return Object.keys(weights)[0];
};
const normal = (mean, sd) => mean + sd * Math.sqrt(-2 * Math.log(rnd() || 1e-9)) * Math.cos(2 * Math.PI * rnd());

// Angelaktivität je Monat (Jan..Dez) und Fangwahrscheinlichkeit je Angeltag
const ACTIVITY = [2, 2, 4, 7, 9, 10, 11, 10, 8, 6, 3, 2];
const SUCCESS = [0.35, 0.35, 0.5, 0.65, 0.75, 0.8, 0.8, 0.75, 0.7, 0.6, 0.45, 0.35];
// Arten mit Häufigkeit, Länge (Mittel, Streuung) und fiktivem Mindestmaß für das Beispiel
const SPECIES = {
  Rotauge: [30, 22, 5, 0], Barsch: [18, 22, 6, 0], Aal: [9, 58, 12, 50], Döbel: [10, 38, 9, 0],
  Bachforelle: [6, 31, 7, 28], Karpfen: [5, 58, 12, 35], 'Brasse (Brachse)': [7, 42, 9, 0],
  Hecht: [5, 66, 14, 50], Zander: [4, 52, 10, 45], Äsche: [3, 33, 6, 0], Barbe: [4, 50, 11, 0],
  Aland: [3, 38, 8, 0], Ukelei: [3, 14, 2, 0], Gründling: [2, 12, 2, 0], Sonstige: [1, 18, 4, 0],
};
const SONSTIGE = ['Sonnenbarsch', 'Schwarzmundgrundel', 'Kesslergrundel'];
const CLOSED = { Hecht: [1, 2, 3], Zander: [1, 2, 3], Bachforelle: [0, 1, 9, 10, 11] }; // Monatsindex
const FIRST = ['Anna', 'Bernd', 'Carla', 'Dieter', 'Eva', 'Frank', 'Gabi', 'Heinz', 'Inge', 'Jörg',
  'Karin', 'Lutz', 'Monika', 'Norbert', 'Olga', 'Paul', 'Renate', 'Stefan', 'Tanja', 'Uwe'];
const LAST = ['Muster', 'Beispiel', 'Probe', 'Test', 'Fiktiv', 'Erfunden', 'Zufall'];

mkdirSync(outDir, { recursive: true });
for (let n = 0; n < COUNT; n += 1) {
  const keen = rnd() < 0.06 ? 0 : 0.3 + rnd() * 1.7; // manche angeln viel, manche kaum, einige gar nicht
  const home = 1 + Math.floor(rnd() * 6);       // Lieblingsstrecke
  const catches = []; const blankDays = []; const used = new Set();
  ACTIVITY.forEach((act, m) => {
    const days = Math.round(act * keen * (0.5 + rnd()) / 2);
    for (let d = 0; d < days; d += 1) {
      const day = 1 + Math.floor(rnd() * 28);
      const date = `${YEAR}-${String(m + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
      if (used.has(date)) continue;
      used.add(date);
      if (rnd() > SUCCESS[m]) { blankDays.push(date); continue; }
      const stretch = rnd() < 0.6 ? `s${home}` : `s${1 + Math.floor(rnd() * 6)}`;
      const fish = 1 + Math.floor(rnd() * 3);
      for (let f = 0; f < fish; f += 1) {
        const species = pick(Object.fromEntries(Object.entries(SPECIES).map(([k, v]) => [k, v[0]])));
        const [, mean, sd, minSize] = SPECIES[species];
        const len = Math.max(5, Math.min(140, Math.round(normal(mean, sd))));
        const closed = (CLOSED[species] || []).includes(m);
        const kept = species !== 'Äsche' && !closed && len >= minSize && rnd() < 0.7;
        const note = species === 'Sonstige' ? SONSTIGE[Math.floor(rnd() * SONSTIGE.length)] : '';
        catches.push({ id: `c${n}-${catches.length}`, date, stretchId: stretch, species, lengthCm: len, kept, note });
      }
    }
  });
  const state = {
    schema: 1, year: YEAR, catches, blankDays,
    profile: { name: `${FIRST[Math.floor(rnd() * FIRST.length)]} ${LAST[Math.floor(rnd() * LAST.length)]}`, memberNo: String(2000 + n) },
  };
  writeFileSync(join(outDir, `Fangliste_${YEAR}_${2000 + n}.pdf`), buildPdf(state, new Date(YEAR, 11, 28, 19, n % 60)));
}
console.log(`${COUNT} fiktive Fanglisten geschrieben nach ${outDir}`);
