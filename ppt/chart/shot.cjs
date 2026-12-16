// ppt/chart/그래프_5장.html → ppt/그래프_5장_넘침.png (1920x1080, 2배 해상도)
const { chromium } = require("playwright"); const path = require("path");
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
  await p.goto("file://" + path.join(__dirname, "그래프_5장.html")); await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: path.join(__dirname, "../그래프_5장_넘침.png") }); await b.close();
})();
