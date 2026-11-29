/// <reference types="node" />
// v0.4 phonics & pronunciation: every new screen renders, every game can be finished by a
// "perfect child", and the mic practice really records and plays back (Chromium's fake mic).
import { expect, test, type Page } from '@playwright/test';
import { boot, go, saved, seedRecordings } from './helpers';

/** All 26 English letter sounds, as if recorded in the Voice Studio. */
const EN_SOUNDS = 'abcdefghijklmnopqrstuvwxyz'.split('').map((l) => `en-s-${l}`);

// the fake microphone flags live in playwright.config.ts
test.use({ permissions: ['microphone'] });

/** Play a PickGame (pairs / hunt / friends) perfectly: answer each round once it is on screen. */
async function playPick(page: Page, rounds: number) {
  for (let k = 0; k < rounds; k++) {
    await expect(page.locator('.round-dots span.on')).toHaveCount(k, { timeout: 8000 });
    const id = await page.locator('.pick-prompt').getAttribute('data-target');
    await page.locator(`.choice[data-id="${id}"]`).click();
  }
  await expect(page.locator('.celebrate')).toBeVisible({ timeout: 8000 });
}

test('phonics screens render without errors and the home has the two new tiles', async ({ page }) => {
  const errors = await boot(page);
  await expect(page.locator('.home-tile')).toHaveCount(8);
  for (const r of ['/sounds', '/sounds/mouth', '/sounds/mouth/dda', '/abc', '/abc/a', '/abc/x', '/abc/hunt', '/sounds/blend/ne', '/sounds/blend/en',
    '/sounds/pairs/ne', '/sounds/pairs/en', '/sounds/friends', '/sounds/friends/game']) {
    await go(page, r);
    await expect(page.locator('.screen').first()).toBeVisible();
    await page.waitForTimeout(250);
  }
  expect(errors).toEqual([]);
});

test('mouth map: tapping letters shows where the sound is made; one per row earns the sticker', async ({ page }) => {
  await boot(page);
  await go(page, '/sounds/mouth/ka');
  const cell = (ch: string) => page.locator('.vt-cell', { hasText: new RegExp(`^${ch}$`) });
  await cell('भ').click();
  await expect(page.locator('.mouth-letter')).toHaveText('भ');
  await expect(page.locator('.feel')).toHaveCount(2); // भ: air + buzz
  await expect(page.locator('.vt-row.active .vt-cell.sel')).toHaveText('भ');
  await expect.poll(async () => (await saved(page)).soundsHeard ?? []).toContain('ne:bha');
  await expect(page.locator('.mouth-book')).toHaveCount(0); // भ: school books agree with speech
  for (const ch of ['क', 'च', 'ट', 'त']) await cell(ch).click();
  await expect.poll(async () => (await saved(page)).stickers ?? []).toContain('mouthmap');
  // श: shown where it is said (with स), plus the school-book place
  await page.locator('.vt-extra .vt-cell', { hasText: /^श$/ }).click();
  await expect(page.locator('.mouth-book')).toContainText('तालव्य');
});

test('lesson shows how the letter is made and links to the mouth map', async ({ page }) => {
  await boot(page);
  await go(page, '/learn/kha');
  await expect(page.locator('.phon-chips .pc')).toHaveCount(2); // throat + air
  await page.locator('.phon-chips').click();
  await expect(page.locator('.mouth-letter')).toHaveText('ख');
});

test('ABC: letter pages step through a–z; hearing s a t p i n earns the sticker', async ({ page }) => {
  await boot(page);
  await go(page, '/abc');
  await expect(page.locator('.abc-tile')).toHaveCount(26);
  await page.locator('.abc-tile').first().click();
  await expect(page.locator('.abc-big')).toHaveText('s');
  await expect(page.locator('.friend-chip .fc-ne')).toHaveText('स');
  for (const ch of ['a', 't', 'p', 'i', 'n']) {
    await page.locator('.abc-nav .big-arrow').last().click();
    await expect(page.locator('.abc-big')).toHaveText(ch);
  }
  await expect.poll(async () => (await saved(page)).stickers ?? []).toContain('abc');
  // x is heard at the END of fox — the highlighted letter is the last one
  await go(page, '/abc/x');
  await expect(page.locator('.en-word b')).toHaveText('x');
  await expect(page.locator('.en-word')).toHaveText('fox');
});

for (const lang of ['en', 'ne'] as const) {
  test(`blend (${lang}): run the sounds together, pick the picture, finish`, async ({ page }) => {
    await boot(page);
    if (lang === 'en') await seedRecordings(page, EN_SOUNDS); // English blending needs real sounds
    await go(page, `/sounds/blend/${lang}`);
    for (let k = 0; k < 5; k++) {
      await expect(page.locator('.round-dots span.on')).toHaveCount(k, { timeout: 8000 });
      const word = await page.locator('.blend-card').getAttribute('data-word');
      await page.locator('.blend-demo').click();
      await page.locator(`.choice[data-id="${word}"]`).click({ timeout: 15000 });
    }
    await expect(page.locator('.celebrate')).toBeVisible({ timeout: 8000 });
    const st = await saved(page);
    expect(st.nodes?.[`SB:${lang}`]).toBe(3);
    expect(st.stickers).toContain('blend');
  });
}

test('blend: dragging along the arrow lights every sound in order', async ({ page }) => {
  await boot(page, undefined, 6);
  await seedRecordings(page, EN_SOUNDS);
  await go(page, '/sounds/blend/en');
  const track = page.locator('.blend-track');
  const box = (await track.boundingBox())!;
  const y = box.y + box.height / 2;
  await page.mouse.move(box.x + 2, y);
  await page.mouse.down();
  for (let x = box.x + 2; x <= box.x + box.width; x += 12) await page.mouse.move(x, y);
  await page.mouse.up();
  await expect(page.locator('.blend-part.lit')).toHaveCount(3); // CVC, age 6 = every sound
  await expect(page.locator('.blend-parts.joined')).toBeVisible();
});

test('age 3 blends bigger chunks (onset + rime) before single sounds', async ({ page }) => {
  await boot(page, undefined, 3);
  await seedRecordings(page, EN_SOUNDS);
  await go(page, '/sounds/blend/en');
  await expect(page.locator('.blend-part')).toHaveCount(2);
});

test('minimal pairs (Nepali): हावा / जिब्रो differences, finish with the ears sticker', async ({ page }) => {
  await boot(page);
  await go(page, '/sounds/pairs/ne');
  await expect(page.locator('.choice')).toHaveCount(2);
  await playPick(page, 6);
  await expect.poll(async () => (await saved(page)).stickers ?? []).toContain('ears');
  expect((await saved(page)).nodes?.['SP:ne']).toBe(3);
});

test('minimal pairs (English) and sound hunt can be completed', async ({ page }) => {
  await boot(page);
  await go(page, '/sounds/pairs/en');
  await playPick(page, 6);
  await expect.poll(async () => (await saved(page)).nodes?.['SP:en']).toBe(3); // saves are debounced
  await seedRecordings(page, EN_SOUNDS);
  await go(page, '/abc/hunt');
  await playPick(page, 6);
  await expect.poll(async () => (await saved(page)).nodes?.['SH:en']).toBe(3);
  expect((await saved(page)).nodes?.['SP:en']).toBe(3);
});

test('sound friends: the table and the game', async ({ page }) => {
  await boot(page);
  await go(page, '/sounds/friends');
  await expect(page.locator('.friend-pair').first()).toBeVisible();
  await expect(page.locator('.only-card')).toHaveCount(3); // folded under "For grown-ups"
  await seedRecordings(page, EN_SOUNDS);
  await go(page, '/sounds/friends');
  await page.locator('.words-play').click();
  await playPick(page, 6);
  await expect.poll(async () => (await saved(page)).stickers ?? []).toContain('friends');
});

test('mic practice records the child and plays it back next to the model', async ({ page }) => {
  const errors = await boot(page);
  await go(page, '/abc/s');
  const echo = page.locator('.echo').last();
  await echo.locator('.echo-mic').click();
  await expect(echo).toHaveClass(/phase-record/, { timeout: 10000 });
  await expect(echo).toHaveClass(/phase-(play|idle)/, { timeout: 8000 });
  await expect(echo.locator('.echo-replay')).toBeVisible({ timeout: 15000 }); // "my voice" button
  expect(errors).toEqual([]);
});

test('parents can switch the microphone off: no mic buttons anywhere', async ({ page }) => {
  await boot(page, { v: 2, mic: false, profiles: [{ id: 'p1', avatar: '🐯', name: '', age: 5 }], active: 'p1' });
  for (const r of ['/abc/s', '/learn/ka', '/sounds/mouth/ka']) {
    await go(page, r);
    await expect(page.locator('.screen').first()).toBeVisible();
    await expect(page.locator('.echo-mic')).toHaveCount(0);
  }
});

test('without recorded English sounds, the sound games are locked (never a wrong "tuh")', async ({ page }) => {
  await boot(page);
  await go(page, '/abc');
  await expect(page.locator('.hub-tile.locked')).toHaveCount(2); // sound hunt + English blending
  for (const r of ['/abc/hunt', '/sounds/blend/en', '/sounds/friends/game']) {
    await go(page, r);
    await expect(page.locator('.needs-voice')).toBeVisible();
    await expect(page.locator('.choice')).toHaveCount(0);
  }
  // Nepali blending and the minimal-pair games don't need pure sounds: still open
  await go(page, '/sounds/blend/ne');
  await expect(page.locator('.blend-track')).toBeVisible();
  // recording the sounds unlocks them at once
  await seedRecordings(page, EN_SOUNDS);
  await go(page, '/abc');
  await expect(page.locator('.hub-tile.locked')).toHaveCount(0);
  await go(page, '/abc/hunt');
  await expect(page.locator('.pick-prompt')).toBeVisible();
});

test('Voice Studio: a grown-up records a line, it is kept on the device, and it can be exported', async ({ page }) => {
  await boot(page);
  await go(page, '/parents');
  const q = await page.locator('.gate p b').textContent();
  const W = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'];
  const [a, b] = q!.split('×').map((w) => W.indexOf(w.trim()));
  await page.locator('.gate-opts .btn', { hasText: new RegExp(`^${a * b}$`) }).click();
  await page.locator('.studio-entry .btn').click();
  await expect(page.locator('.studio-card')).toBeVisible();
  const id = await page.locator('.studio-card').getAttribute('data-clip');
  expect(id).toBe('ui-hello');
  await page.locator('.rec-btn').click();
  await expect(page.locator('.rec-btn.rec')).toBeVisible({ timeout: 5000 });
  await page.waitForTimeout(1600); // Chromium's fake microphone plays a beep each second
  await page.locator('.rec-btn').click();
  await expect(page.locator('.studio-row.done')).toHaveCount(1, { timeout: 10000 });
  await expect(page.locator('.studio-tab.on small')).toHaveText(/^1\//);
  // saved in IndexedDB as a cleaned WAV
  const stored = await page.evaluate(async (id) => {
    const db: IDBDatabase = await new Promise((res) => { const r = indexedDB.open('akshar-yatra-voice', 1); r.onsuccess = () => res(r.result); });
    const rec = await new Promise<{ blob: Blob; ms: number }>((res) => { const g = db.transaction('clips').objectStore('clips').get(id!); g.onsuccess = () => res(g.result); });
    const head = new Uint8Array(await rec.blob.arrayBuffer()).slice(0, 4);
    return { type: rec.blob.type, ms: rec.ms, riff: String.fromCharCode(...head) };
  }, id);
  expect(stored.riff).toBe('RIFF');
  expect(stored.type).toBe('audio/wav');
  expect(stored.ms).toBeGreaterThan(50);
  // export: a zip with the clip and a manifest
  const [dl] = await Promise.all([page.waitForEvent('download'), page.locator('.studio-foot .btn.sky').click()]);
  expect(dl.suggestedFilename()).toMatch(/^akshar-yatra-voices-\d{4}-\d{2}-\d{2}\.zip$/);
  const chunks: Uint8Array[] = await (await dl.createReadStream()).toArray();
  const zip = new TextDecoder('latin1').decode(new Uint8Array(chunks.flatMap((c) => [...c])));
  expect(zip.startsWith('PK')).toBe(true);
  expect(zip).toContain('ui-hello.wav');
  expect(zip).toContain('manifest.json');
});

test('Voice Studio session: pronunciation guide, Space to record, and loading a voice artist\'s zip', async ({ page }) => {
  await boot(page);
  await go(page, '/parents');
  const q = await page.locator('.gate p b').textContent();
  const W = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'];
  const [a, b] = q!.split('×').map((w) => W.indexOf(w.trim()));
  await page.locator('.gate-opts .btn', { hasText: new RegExp(`^${a * b}$`) }).click();
  await page.locator('.studio-entry .btn').click();
  // letters tab: every line shows how to say it
  await page.locator('.studio-tab', { hasText: 'Letters' }).or(page.locator('.studio-tab', { hasText: 'अक्षर' })).first().click();
  await expect(page.locator('.studio-card')).toHaveAttribute('data-clip', 'letter-a');
  await expect(page.locator('.studio-pron .sp-ipa')).toHaveText('/ʌ/');
  await page.keyboard.press('ArrowRight');
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('.studio-card')).toHaveAttribute('data-clip', 'chant-a');
  // Space records and stops (fake mic); a clean take would auto-advance, the fake beep is "too loud"
  await page.keyboard.press('Space');
  await expect(page.locator('.rec-btn.rec')).toBeVisible({ timeout: 5000 });
  await page.waitForTimeout(1500);
  await page.keyboard.press('Space');
  await expect(page.locator('.studio-row.done')).toHaveCount(1, { timeout: 10000 });
  // load a voice artist's zip (another tool's format: deflated, in a folder, plus junk)
  const zip = await page.evaluate(async () => {
    const enc = new TextEncoder();
    const wav = new Uint8Array(1044); wav.set(enc.encode('RIFF'), 0);
    // build a stored zip by hand with two known ids and one unknown
    const files = [{ name: 'session/letter-ka.wav', data: wav }, { name: 'session/en-s-t.wav', data: wav }, { name: 'notes/readme.txt', data: enc.encode('hi') }, { name: 'session/oops-unknown.wav', data: wav }];
    const crcT = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
    const crc = (d: Uint8Array) => { let c = 0xffffffff; for (const x of d) c = crcT[(c ^ x) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
    const parts: number[] = [], cen: number[] = [];
    const u16 = (a: number[], v: number) => a.push(v & 255, (v >>> 8) & 255);
    const u32 = (a: number[], v: number) => a.push(v & 255, (v >>> 8) & 255, (v >>> 16) & 255, (v >>> 24) & 255);
    for (const f of files) {
      const nm = enc.encode(f.name), off = parts.length, c = crc(f.data);
      u32(parts, 0x04034b50); u16(parts, 20); u16(parts, 0); u16(parts, 0); u16(parts, 0); u16(parts, 0); u32(parts, c); u32(parts, f.data.length); u32(parts, f.data.length); u16(parts, nm.length); u16(parts, 0);
      parts.push(...nm, ...f.data);
      u32(cen, 0x02014b50); u16(cen, 20); u16(cen, 20); u16(cen, 0); u16(cen, 0); u16(cen, 0); u16(cen, 0); u32(cen, c); u32(cen, f.data.length); u32(cen, f.data.length); u16(cen, nm.length); u16(cen, 0); u16(cen, 0); u16(cen, 0); u16(cen, 0); u32(cen, 0); u32(cen, off);
      cen.push(...nm);
    }
    const end: number[] = []; u32(end, 0x06054b50); u16(end, 0); u16(end, 0); u16(end, files.length); u16(end, files.length); u32(end, cen.length); u32(end, parts.length); u16(end, 0);
    return [...parts, ...cen, ...end];
  });
  await page.locator('.studio-foot input[type=file]').setInputFiles({ name: 'artist.zip', mimeType: 'application/zip', buffer: Buffer.from(zip) });
  await expect(page.locator('.studio-msg')).toContainText(/2/);
  // letter-ka is now recorded: Letters tab shows it done, and the app will play it
  await expect(page.locator('.studio-row.done')).toHaveCount(2); // chant-a (recorded above) + letter-ka
});
