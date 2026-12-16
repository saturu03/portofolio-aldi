/**
 * Browser smoke test for the Hungry Shark portfolio page.
 * Uses an already installed Chrome/Edge via playwright-core (no browser download).
 */

const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const ROOT = path.resolve(__dirname, '..');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:8765';
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const SHOT = path.join(ROOT, 'game-development', 'hungry-shark', 'tests', 'browser-smoke.png');

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME,
    headless: true,
    args: ['--autoplay-policy=no-user-gesture-required'],
  });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const errors = [];

  page.on('pageerror', (error) => errors.push(`pageerror: ${error.message}`));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(`console: ${message.text()}`);
  });
  page.on('response', (response) => {
    if (response.status() >= 400) errors.push(`http ${response.status()}: ${response.url()}`);
  });

  const results = {};

  // 1. Old pages still load.
  for (const route of [
    '/index.html',
    '/portfolio.html',
    '/about.html',
    '/service.html',
    '/contact.html',
    '/website-berita/index.html',
    '/website-berita/nasional.html',
    '/website-berita/teknologi.html',
    '/website-berita/pendidikan.html',
    '/website-berita/olahraga.html',
    '/website-berita/hiburan.html',
  ]) {
    const response = await page.goto(BASE + route, { waitUntil: 'domcontentloaded' });
    results[route] = response && response.status();
  }

  // 2. Game route loads.
  const gameResponse = await page.goto(BASE + '/games/hungry-shark/index.html', {
    waitUntil: 'domcontentloaded',
  });
  results.gameRoute = gameResponse && gameResponse.status();

  // 3. Card and navbar links exist on portfolio.
  await page.goto(BASE + '/portfolio.html', { waitUntil: 'domcontentloaded' });
  results.portfolioCard = await page.locator('a[href="games/hungry-shark/index.html"]').count();
  results.newsPortfolioCard = await page.locator('a[href="website-berita/index.html"]').count();

  // 3a. Portal berita: tombol baca selengkapnya menuju halaman artikel masing-masing.
  await page.goto(BASE + '/website-berita/index.html', { waitUntil: 'domcontentloaded' });
  results.newsReadMoreLinks = await page.locator('.news-item .read-more').evaluateAll((links) =>
    links.map((link) => link.getAttribute('href'))
  );

  results.articleParagraphs = {};
  for (const slug of ['nasional', 'teknologi', 'pendidikan', 'olahraga', 'hiburan']) {
    await page.goto(BASE + `/website-berita/${slug}.html`, { waitUntil: 'domcontentloaded' });
    results.articleParagraphs[slug] = await page.locator('.article-content p').count();
  }

  // 4. Player iframe actually renders a Scratch canvas.
  await page.goto(BASE + '/games/hungry-shark/index.html', { waitUntil: 'domcontentloaded' });
  const frame = page.frameLocator('#game-frame');
  await frame.locator('canvas.sc-canvas').waitFor({ state: 'attached', timeout: 45000 });
  results.canvas = await frame.locator('canvas.sc-canvas').count();

  // 5. Dismiss the TurboWarp launch overlay, then click the green flag.
  //    (Both are user gestures; the second one also unlocks audio.)
  await page.evaluate(() => document.getElementById('game-frame').scrollIntoView({ block: 'center' }));
  const launch = frame.locator('#launch');
  if (await launch.isVisible().catch(() => false)) {
    await launch.click({ force: true, timeout: 10000 });
    results.launchClicked = true;
  } else {
    results.launchClicked = false;
  }
  await page.waitForTimeout(600);

  const flag = frame.locator('.green-flag-button');
  if (await flag.count()) {
    await flag.first().click({ force: true, timeout: 10000 });
    results.greenFlagClicked = true;
  } else {
    results.greenFlagClicked = false;
  }

  await page.waitForTimeout(1000);
  results.canvasAfterStart = await frame.locator('canvas.sc-canvas').count();
  results.playerTitle = await frame.locator('title').textContent().catch(() => null);

  const scratchFrame = () => page.frames().find((f) => f.url().includes('player/index.html'));
  const state = () => scratchFrame().evaluate(() => {
    const stage = vm.runtime.targets[0];
    const shark = vm.runtime.targets.find((t) => t.getName() === 'Shark');
    const fish = vm.runtime.targets.find((t) => t.getName() === 'Fish A');
    const predator = vm.runtime.targets.find((t) => t.getName() === 'Predator');
    return {
      x: shark.x,
      score: stage.lookupVariableByNameAndType('score', '').value,
      lives: stage.lookupVariableByNameAndType('lives', '').value,
      sharkVisible: shark.visible,
      fishVisible: fish.visible,
      threads: vm.runtime.threads.length,
    };
  });
  const placeOnShark = (name) => scratchFrame().evaluate((spriteName) => {
    const shark = vm.runtime.targets.find((t) => t.getName() === 'Shark');
    const other = vm.runtime.targets.find((t) => t.getName() === spriteName);
    other.x = shark.x;
    other.y = shark.y;
  }, name);

  await scratchFrame().evaluate(() => window.focus());
  const beforeMove = await state();
  await page.keyboard.down('ArrowRight');
  await page.waitForTimeout(500);
  await page.keyboard.up('ArrowRight');
  const afterMove = await state();
  results.arrowKeyMovedShark = afterMove.x > beforeMove.x;

  // Collision checks: place a sprite on the shark and let Scratch detect it.
  for (let attempt = 0; attempt < 6 && (await state()).score === 0; attempt++) {
    await placeOnShark('Fish A');
    await page.waitForTimeout(180);
  }
  results.scoreAfterEating = (await state()).score;

  const livesBefore = (await state()).lives;
  for (let attempt = 0; attempt < 6 && (await state()).lives === livesBefore; attempt++) {
    await placeOnShark('Predator');
    await page.waitForTimeout(180);
  }
  results.livesAfterPredator = (await state()).lives;

  await scratchFrame().evaluate(() => {
    vm.runtime.targets[0].lookupVariableByNameAndType('lives', '').value = 0;
  });
  await page.waitForTimeout(400);
  results.sharkVisibleAfterGameOver = (await state()).sharkVisible;

  await scratchFrame().evaluate(() => window.focus());
  await page.keyboard.press('Space');
  await page.waitForTimeout(500);
  const restarted = await state();
  results.scoreAfterRestart = restarted.score;
  results.livesAfterRestart = restarted.lives;
  results.sharkVisibleAfterRestart = restarted.sharkVisible;

  results.fullscreenSupported = await page.locator('#game-frame').evaluate((el) =>
    Boolean(el.hasAttribute('allowfullscreen') && el.requestFullscreen)
  );

  // 6. Download link points at the real SB3.
  const downloadUrl = await page.locator('a[download="Game_Final.sb3"]').getAttribute('href');
  const dlResponse = await page.request.get(new URL(downloadUrl, page.url()).toString());
  results.downloadStatus = dlResponse.status();
  results.downloadBytes = (await dlResponse.body()).length;

  await page.screenshot({ path: SHOT, fullPage: true });
  await browser.close();

  console.log(JSON.stringify({ results, errors }, null, 2));

  const expectedNewsLinks = ['nasional.html', 'teknologi.html', 'pendidikan.html', 'olahraga.html', 'hiburan.html'];
  const newsPagesOk = ['nasional', 'teknologi', 'pendidikan', 'olahraga', 'hiburan']
    .every((slug) => results.articleParagraphs[slug] >= 4);

  const failed = errors.length > 0 ||
    results['/website-berita/index.html'] !== 200 ||
    results.newsPortfolioCard !== 1 ||
    JSON.stringify(results.newsReadMoreLinks) !== JSON.stringify(expectedNewsLinks) ||
    !newsPagesOk ||
    results.gameRoute !== 200 ||
    results.portfolioCard !== 1 ||
    !results.canvas ||
    !results.canvasAfterStart ||
    !results.arrowKeyMovedShark ||
    results.scoreAfterEating < 1 ||
    results.livesAfterPredator >= 3 ||
    results.sharkVisibleAfterGameOver !== false ||
    results.livesAfterRestart !== 3 ||
    results.sharkVisibleAfterRestart !== true ||
    !results.fullscreenSupported ||
    results.downloadStatus !== 200 ||
    results.downloadBytes < 10000;
  if (failed) process.exit(1);
}

main().catch((error) => {
  console.error('Browser test failed:', error);
  process.exit(1);
});
