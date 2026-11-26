// Render concept_sheet.svg -> concept_sheet.png with the preinstalled Chromium.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
(async () => {
  const svgPath = path.resolve(process.argv[2] || 'concept_sheet.svg');
  const out = process.argv[3] || 'concept_sheet.png';
  const scale = Number(process.argv[4] || 1);
  const svg = fs.readFileSync(svgPath, 'utf8');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 2100, height: 1300 }, deviceScaleFactor: scale });
  await page.setContent(`<html><body style="margin:0">${svg}</body></html>`);
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width: 2100, height: 1300 } });
  await browser.close();
  console.log('wrote', out);
})();
