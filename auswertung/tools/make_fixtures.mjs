// Erzeugt Test-PDFs mit dem Original-Code der Fangliste-App (../index.html).
// Aufruf: node tools/make_fixtures.mjs <pfad/zu/index.html> <zielordner>
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const [, , indexPath, outDir] = process.argv;
if (!indexPath || !outDir) {
  console.error('Aufruf: node tools/make_fixtures.mjs <index.html> <zielordner>');
  process.exit(2);
}
const html = readFileSync(indexPath, 'utf8');
const start = html.indexOf('const __m = {};');
const end = html.indexOf('__m["storage"] = (() => {');
if (start < 0 || end < 0) throw new Error('Module der App nicht gefunden');
// Nur reine Module (config, font-widths, model, pdf-writer, report) – kein DOM-Code.
const mods = new Function(`${html.slice(start, end)}; return __m;`)();
const { buildPdf } = mods.report;

const created = new Date(2027, 11, 20, 18, 30);
const lists = {
  'member_1001.pdf': {
    profile: { name: 'Erika Muster', memberNo: '1001' },
    catches: [
      ['2027-04-03', 's1', 'Aal', 62, true, ''],
      ['2027-04-03', 's1', 'Rotauge', 18, true, ''],
      ['2027-05-14', 's2', 'Barsch', 27, true, ''],
      ['2027-05-14', 's2', 'Barsch', 31, false, ''],
      ['2027-06-21', 's4', 'Äsche', 38, false, ''],
      ['2027-07-09', 's6', 'Hecht', 74, true, 'Kunstköder'],
      ['2027-07-10', 's6', 'Sonstige', 22, false, 'Sonnenbarsch =1+1'],
      ['2027-09-30', 's5', 'Bachforelle', 34, true, ''],
    ],
    blankDays: ['2027-03-12', '2027-03-19', '2027-08-02', '2027-08-03'],
  },
  'member_1002.pdf': {
    profile: { name: 'Max Beispiel', memberNo: '1002' },
    catches: Array.from({ length: 70 }, (_, i) => {
      const month = 1 + (i % 12);
      const day = 1 + (i % 27);
      const sp = ['Aal', 'Barsch', 'Karpfen', 'Rotauge', 'Döbel', 'Zander', 'Brasse (Brachse)'][i % 7];
      const len = 15 + ((i * 7) % 60);
      return [`2027-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`,
        `s${1 + (i % 6)}`, sp, len, i % 3 !== 0,
        i === 5 ? 'Sehr lange Notiz, die im PDF abgeschnitten werden muss, weil sie nicht in die Spalte passt' : ''];
    }),
    blankDays: ['2027-02-05', '2027-11-11'],
  },
  'member_empty.pdf': {
    profile: { name: 'Nullmeldung', memberNo: '1003' },
    catches: [],
    blankDays: ['2027-06-01'],
  },
};

mkdirSync(outDir, { recursive: true });
for (const [file, l] of Object.entries(lists)) {
  const state = {
    schema: 1, year: 2027, profile: l.profile, blankDays: l.blankDays,
    catches: l.catches.map(([date, stretchId, species, lengthCm, kept, note], i) => ({
      id: `c${i}`, date, stretchId, species, lengthCm, kept, note,
    })),
  };
  writeFileSync(join(outDir, file), buildPdf(state, created));
  console.log(`geschrieben: ${file}`);
}
