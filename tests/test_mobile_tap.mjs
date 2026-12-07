// Run via node tests/test_mobile_tap.mjs (PLAYWRIGHT_MODULE, CHROME_PATH and EVIDENCE_DIR optional).
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = fileURLToPath(new URL('../', import.meta.url));
const evidence = process.env.EVIDENCE_DIR || join(root, 'scratch', 'mobile-tap');
await mkdir(evidence, { recursive: true });
const server = spawn('python', ['-B', '-u', '-m', 'http.server', '0', '--bind', '127.0.0.1'], { cwd: root });
let browser;
try {
  const url = await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.once('exit', code => reject(new Error('HTTP server exit: ' + code)));
    server.stdout.on('data', buffer => {
      const port = buffer.toString().match(/port (\d+)/)?.[1];
      if (port) resolve('http://127.0.0.1:' + port + '/');
    });
  });
  browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  const errors = [];
  async function open(size, mobile = true) {
    const page = await browser.newPage({ viewport: size, isMobile: mobile, hasTouch: mobile });
    page.on('pageerror', err => errors.push(err.message));
    page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
    await page.goto(url);
    await page.waitForFunction(() => document.querySelector('#paper svg') && +document.querySelector('#startBar').max === 104);
    return page;
  }
  const portrait = { width: 390, height: 844 };
  const page = await open(portrait);
  const dock = page.locator('#playbackDock');
  const play = page.locator('#btnPlay');
  const pad = page.locator('#btnTapPad');
  const follow = page.locator('#followScore');
  const status = page.locator('#statusText');
  const scrollY = () => page.evaluate(() => window.scrollY);
  const setY = y => page.evaluate(y => window.scrollTo(0, y), y);
  const dockBox = async () => {
    const box = await dock.boundingBox();
    assert.equal(await dock.evaluate(el => getComputedStyle(el).position), 'fixed');
    assert.ok(box.y >= 640 && Math.abs(box.y + box.height - 844) < 1, JSON.stringify(box));
    assert.ok(await play.evaluate(el => el === document.elementFromPoint(el.getBoundingClientRect().x + 5, el.getBoundingClientRect().y + 5)));
    return box;
  };
  const step2 = async p => {
    await p.locator('#choirView summary').click();
    await p.locator('#stepBar [data-step="2"]').click();
    await p.locator('#choirView summary').click();
  };
  const start = async bar => {
    await page.locator('#startBar').fill(String(bar));
    await page.locator('#bpm').fill('180');
    await setY(0);
    await play.tap();
    await page.waitForFunction(() => document.querySelector('#paper .abcjs-highlight'));
  };
  const noOverflow = p => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  assert(await noOverflow(page));
  const initial = await dockBox();
  for (const y of [1500, 1e6]) {
    await setY(y);
    assert.deepEqual(await dockBox(), initial);
  }
  await step2(page);
  assert.ok((await pad.boundingBox()).height >= 56);
  await start(20);
  assert.ok(await scrollY() > 500);
  await page.waitForFunction(() => {
    const r = document.querySelector('#paper .abcjs-highlight')?.getBoundingClientRect();
    return r && r.top >= 60 && r.bottom <= document.querySelector('#playbackDock').getBoundingClientRect().top - 12;
  });
  await dockBox();
  for (let i = 0; i < 8; i++) {
    await pad.tap();
    assert.match(await status.textContent(), /(?:卡准|偏早|偏晚) \d+ ms|请跟敲下一个音符/);
  }
  assert.deepEqual(await page.evaluate(() => [visualViewport.scale, String(getSelection())]), [1, '']);
  await page.screenshot({ path: join(evidence, '390x844-playing.png') });

  const pausedY = await scrollY() - 400;
  await page.evaluate(y => {
    document.querySelector('#paper').dispatchEvent(new TouchEvent('touchstart', { bubbles: true }));
    window.scrollTo(0, y);
  }, pausedY);
  assert.match(await follow.textContent(), /已暂停跟随/);
  const oldIndex = await page.locator('#paper .abcjs-highlight').first().getAttribute('class');
  await page.waitForTimeout(2100);
  assert.ok(Math.abs(await scrollY() - pausedY) <= 10, 'manual scroll was overridden');
  assert.notEqual(await page.locator('#paper .abcjs-highlight').first().getAttribute('class'), oldIndex);
  await page.screenshot({ path: join(evidence, '390x844-manual-pause.png') });
  await follow.tap();
  await page.waitForFunction(y => Math.abs(window.scrollY - y) > 50, pausedY);
  await page.locator('#paper').dispatchEvent('touchstart');
  await page.waitForFunction(() => document.querySelector('#followScore').textContent.includes('暂停'));
  const parkedY = await scrollY();
  await page.waitForTimeout(3200);
  assert.equal(await scrollY(), parkedY);
  await page.waitForFunction(() => document.querySelector('#followScore').textContent.endsWith('开'), null, { timeout: 1800 });
  await play.tap();
  const stopped = await scrollY();
  await page.waitForTimeout(500);
  assert.equal(await scrollY(), stopped);
  assert.equal(await page.locator('#paper .abcjs-highlight, #beatLamps .on-weak, #beatLamps .on-strong').count(), 0);

  await follow.tap();
  assert.equal(await follow.getAttribute('aria-pressed'), 'false');
  await start(20);
  assert.equal(await scrollY(), 0);
  await play.tap();
  for (const [song, count] of [['viva', 104], ['hfig', 54]]) {
    await page.locator('#songSelect').selectOption(song);
    await page.waitForFunction(count => +document.querySelector('#startBar').max === count && document.querySelector('#statusText').textContent.includes('完整展开'), count);
    const score = page.locator('#paper svg:visible');
    await score.waitFor({ timeout: 5000 });
    await setY(1e6);
    const last = await score.evaluate(el => el.getBoundingClientRect().toJSON());
    const bottomDock = await dockBox();
    assert.ok(last.height > 0 && last.bottom > 0 && last.bottom < bottomDock.y, song + ': last staff not visible above dock ' + JSON.stringify(last));
  }
  await page.screenshot({ path: join(evidence, '390x844-last-staff.png') });
  // Use the last sung HFIG measure to verify natural completion/settlement without fast-forwarding Web Audio.
  await follow.tap();
  await start(52);
  await pad.tap();
  assert.match(await status.textContent(), /ms/);
  await page.waitForFunction(() => document.querySelector('#statusText').textContent.includes('结算'), null, { timeout: 10000 });
  assert.match(await status.textContent(), /命中 [1-9]\d*\/\d+ 音，平均误差 ±\d+ ms/);
  await page.locator('#tabScales').click();
  assert.equal(await dock.isVisible(), false);
  await page.locator('#tabChoir').click();
  await page.setViewportSize({ width: 844, height: 390 });
  await page.waitForTimeout(350);
  assert(await noOverflow(page), 'landscape overflow');
  await page.setViewportSize(portrait);
  assert(await noOverflow(page), 'portrait overflow after resize');
  const small = await open({ width: 360, height: 740 });
  await step2(small);
  assert(await noOverflow(small));
  assert.ok((await small.locator('#btnTapPad').boundingBox()).height >= 56);
  await small.screenshot({ path: join(evidence, '360x740.png') });

  const desktop = await open({ width: 1280, height: 800 }, false);
  await step2(desktop);
  assert.equal(await desktop.locator('#choirView > .sticky-bar').evaluate(el => getComputedStyle(el).position), 'sticky');
  await desktop.locator('#btnPlay').click();
  await desktop.waitForFunction(() => document.querySelector('#paper .abcjs-highlight'));
  await desktop.keyboard.press('Space');
  assert.match(await desktop.locator('#statusText').textContent(), /ms|请跟敲下一个音符/);
  await desktop.locator('#btnPlay').click();
  assert.deepEqual(errors, []);
  console.log('PASS: fixed dock; 8 real touch taps; safe zone; four-second pause/resume; stop; toggle; final notes and natural settlement; mobile sizes; desktop Space; no browser errors');
} finally {
  try { await browser?.close(); } finally { server.kill(); }
}
