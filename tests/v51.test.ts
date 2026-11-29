/// <reference types="node" />
// v0.5.1: pronunciation guide for the voice artist, natural-voice choice, loading a voice artist's zip.
import { execFileSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { LETTERS } from '../src/data/alphabet';
import { CLIP_BY_ID, clipLetter } from '../src/data/clips';
import { NE_PRON } from '../src/data/pronunciation';
import { voiceQuality } from '../src/lib/speech';
import { makeZip, readZip } from '../src/lib/zip';

describe('pronunciation guide', () => {
  it('covers every letter with IPA and a direction in Nepali and English', () => {
    for (const l of LETTERS) {
      const p = NE_PRON[l.id];
      expect(p, l.id).toBeDefined();
      expect(p.ipa.length, l.id).toBeGreaterThan(0);
      expect(p.tip.ne, l.id).toMatch(/[ऀ-ॿ]/);
      expect(p.tip.en.length, l.id).toBeGreaterThan(3);
    }
    expect(Object.keys(NE_PRON).sort()).toEqual(LETTERS.map((l) => l.id).sort());
  });
  it('gets the hard ones right: aspirates, breathy voice, retroflex, ङ, क्ष, ज्ञ', () => {
    expect(NE_PRON.kha.ipa).toContain('ʰ');
    expect(NE_PRON.bha.ipa).toContain('ʱ');
    expect(NE_PRON.tta.ipa).toContain('ʈ');
    expect(NE_PRON.ta.ipa).toContain('t̪');
    expect(NE_PRON.nga.ipa).toContain('ŋ');
    expect(NE_PRON.ksha.tip.en).toMatch(/chhya/);
    expect(NE_PRON.gya.tip.en).toMatch(/gya/);
    expect(NE_PRON.i.ipa).toBe(NE_PRON.ii.ipa); // same sound, different spelling
  });
  it('letter recording lines carry the guide; studio finds the letter of a clip', () => {
    expect(CLIP_BY_ID['letter-kha'].note).toContain('/kʰʌ/');
    expect(clipLetter('letter-kha')).toBe('kha');
    expect(clipLetter('chant-ka')).toBe('ka');
    expect(clipLetter('en-s-t')).toBeUndefined();
  });
});

describe('natural voices first', () => {
  const v = (name: string, localService = true) => ({ name, localService });
  it('ranks natural / enhanced / Google voices above robotic ones', () => {
    const list = [v('eSpeak Nepali'), v('Microsoft Hemkala Online (Natural) - Nepali (Nepal)', false), v('Lekha'), v('Daniel (Enhanced)'), v('Google UK English Female', false)];
    const sorted = [...list].sort((a, b) => voiceQuality(b) - voiceQuality(a)).map((x) => x.name);
    expect(sorted[0]).toMatch(/Natural/);
    expect(sorted.at(-1)).toMatch(/eSpeak/);
    expect(voiceQuality(v('Daniel (Enhanced)'))).toBeGreaterThan(voiceQuality(v('Daniel')));
  });
});

describe('loading a zip in the browser', () => {
  it('reads the app\'s own (stored) exports', async () => {
    const z = makeZip([{ name: 'letter-ka.wav', data: new Uint8Array([1, 2, 3]) }, { name: 'x/en-s-t.mp3', data: new Uint8Array([9]) }]);
    const back = await readZip(z.buffer);
    expect(back.map((f) => f.name)).toEqual(['letter-ka.wav', 'x/en-s-t.mp3']);
    expect([...back[0].data]).toEqual([1, 2, 3]);
  });
  it('reads deflated zips made by other tools (a voice artist\'s)', async () => {
    const py = "import zipfile,io,sys\nb=io.BytesIO()\nz=zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED)\nz.writestr('voices/letter-ka.wav', b'RIFF'+b'\\x00'*400)\nz.writestr('readme.txt','hi')\nz.close()\nsys.stdout.buffer.write(b.getvalue())";
    const buf = execFileSync('python3', ['-c', py]);
    const back = await readZip(new Uint8Array(buf).buffer);
    const wav = back.find((f) => f.name.endsWith('letter-ka.wav'))!;
    expect(wav.data.length).toBe(404);
    expect(String.fromCharCode(...wav.data.slice(0, 4))).toBe('RIFF');
  });
});
