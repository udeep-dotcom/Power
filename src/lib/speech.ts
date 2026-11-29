// Speech: the single most important (and most fragile) part of an alphabet app for
// pre-readers. Resolution order:
//   1. Recorded clip by a native Nepali speaker  (public/audio/<id>.mp3, listed in manifest.json)
//   2. Android native TTS via @capacitor-community/text-to-speech (Google TTS has ne-NP)
//   3. Browser speechSynthesis — only with a Nepali or Hindi voice; never an English voice
//      reading Devanagari (that produces garbage, which is worse than silence)
//   4. Nothing — callers fall back to visual cues (picture + word)
// Note: Android System WebView does NOT implement speechSynthesis, which is why (2) exists.

import { lineClip } from '../data/clips';
import { getState, type Talk } from './store';
import { getLocal, localIds } from './voicebank';

export type VoiceSource = 'recorded' | 'native' | 'web-ne' | 'web-hi' | 'none';

let manifest: Set<string> | null = null;
/** Clips recorded on this device in the Voice Studio (IndexedDB); they win over bundled ones. */
let local = new Set<string>();
const localUrls = new Map<string, string>();
let webVoice: SpeechSynthesisVoice | null = null;
type NativeTts = { speak(o: object): Promise<void>; stop(): Promise<void>; getSupportedLanguages(): Promise<{ languages: string[] }> };
let nativeTts: NativeTts | null = null;
let nativeLang = 'ne-NP';
let nativeEnglish: NativeTts | null = null;
/** English is UK English (the families' choice): phonics as taught in UK primary schools. */
let nativeEnglishLang = 'en-GB';
let englishVoice: SpeechSynthesisVoice | null = null;
/** offline back-ups: the most natural voices are often online-only and fail without a connection */
let webVoiceLocal: SpeechSynthesisVoice | null = null;
let englishVoiceLocal: SpeechSynthesisVoice | null = null;
const UK = /^en[-_]GB/i;
let currentAudio: HTMLAudioElement | null = null;
let ready: Promise<void> | null = null;

export function initSpeech(): Promise<void> {
  ready ??= (async () => {
    await Promise.all([loadClips(), initNative(), initWeb()]);
  })();
  return ready;
}

async function loadLocal() {
  local = new Set(await localIds());
}

let clipsLoaded: Promise<void> | null = null;
/** Resolves once we know which recordings exist (fast: doesn't wait for text-to-speech voices). */
export function loadClips(): Promise<void> {
  clipsLoaded ??= Promise.all([loadManifest(), loadLocal()]).then(() => clipsChanged());
  return clipsLoaded;
}

function clipsChanged() {
  try { window.dispatchEvent(new CustomEvent('akshar:clips')); } catch { /* not in a browser */ }
}

/** True if a real recording exists for this clip (on this device or bundled with the app). */
export function hasClip(id: string): boolean {
  return local.has(id) || !!manifest?.has(id);
}
export function hasClips(ids: string[]): boolean { return ids.every(hasClip); }

/** The Voice Studio calls these as recordings are saved or deleted. */
export function setLocalClip(id: string, present: boolean): void {
  const u = localUrls.get(id);
  if (u) { URL.revokeObjectURL(u); localUrls.delete(id); }
  if (present) local.add(id); else local.delete(id);
  clipsChanged();
}

async function clipUrl(id: string): Promise<string | null> {
  if (local.has(id)) {
    const cached = localUrls.get(id);
    if (cached) return cached;
    const c = await getLocal(id);
    if (c) { const u = URL.createObjectURL(c.blob); localUrls.set(id, u); return u; }
  }
  return manifest?.has(id) ? `./audio/${id}.mp3` : null;
}

/** Play a recorded clip. Resolves true when it played, false if there is no usable recording. */
async function playClip(id: string | undefined, opts: SpeakOpts = {}): Promise<boolean> {
  if (!id) return false;
  const url = await clipUrl(id);
  if (!url) return false;
  try {
    const a = new Audio(url);
    if (opts.slow) a.playbackRate = 0.7; // browsers keep the pitch when slowing down
    currentAudio = a;
    // "pause" too: stopSpeech() pauses a clip when something else starts talking, and a paused
    // clip never fires "ended" — without this, whoever awaited it (a game round) waits forever.
    const ended = new Promise((r) => { a.onended = r; a.onerror = r; a.onpause = r; });
    await a.play();
    await ended;
    return true;
  } catch { return false; }
}

async function loadManifest() {
  try {
    if (typeof __SINGLE_FILE__ !== 'undefined' && __SINGLE_FILE__) return;
    const res = await fetch('./audio/manifest.json', { cache: 'no-cache' });
    if (res.ok) manifest = new Set((await res.json()).clips as string[]);
  } catch { /* no recordings yet */ }
}

async function initNative() {
  try {
    const { Capacitor } = await import('@capacitor/core');
    if (!Capacitor.isNativePlatform()) return;
    const { TextToSpeech } = await import('@capacitor-community/text-to-speech');
    const { languages } = await TextToSpeech.getSupportedLanguages();
    const ne = languages.find((l) => /^ne/i.test(l));
    const hi = languages.find((l) => /^hi/i.test(l));
    nativeEnglish = TextToSpeech as unknown as NativeTts;
    // Google TTS normally has en-GB; if a phone lacks it, use whatever English it has.
    nativeEnglishLang = languages.find((l) => UK.test(l)) ?? languages.find((l) => /^en/i.test(l)) ?? 'en-GB';
    if (!ne && !hi) return;
    nativeLang = ne ?? hi!;
    nativeTts = TextToSpeech as unknown as NativeTts;
  } catch { /* plugin unavailable */ }
}

/** Browsers list robotic and natural voices side by side; pick the most human-sounding one.
 *  Edge has "… Online (Natural)" voices (including Nepali Hemkala and Sagar), Apple has
 *  "Enhanced"/"Premium", Chrome has "Google …" network voices; eSpeak-style voices go last. */
export function voiceQuality(v: { name: string; localService: boolean }): number {
  const n = v.name;
  return (/natural/i.test(n) ? 50 : 0) + (/neural/i.test(n) ? 40 : 0) + (/premium/i.test(n) ? 35 : 0) + (/enhanced/i.test(n) ? 30 : 0)
    + (/online/i.test(n) ? 20 : 0) + (/google/i.test(n) ? 15 : 0) + (v.localService ? 0 : 5) - (/espeak|compact|robot/i.test(n) ? 60 : 0);
}
const best = <V extends { name: string; localService: boolean }>(list: V[]): V | null =>
  list.length ? [...list].sort((a, b) => voiceQuality(b) - voiceQuality(a))[0] : null;

function initWeb(): Promise<void> {
  return new Promise((resolve) => {
    if (typeof speechSynthesis === 'undefined') return resolve();
    const pick = () => {
      const vs = speechSynthesis.getVoices();
      webVoice = best(vs.filter((v) => /^ne/i.test(v.lang))) ?? best(vs.filter((v) => /^hi/i.test(v.lang)));
      englishVoice = best(vs.filter((v) => UK.test(v.lang))) ?? best(vs.filter((v) => /^en/i.test(v.lang)));
      const local = vs.filter((v) => v.localService);
      webVoiceLocal = best(local.filter((v) => /^ne/i.test(v.lang))) ?? best(local.filter((v) => /^hi/i.test(v.lang)));
      englishVoiceLocal = best(local.filter((v) => UK.test(v.lang))) ?? best(local.filter((v) => /^en/i.test(v.lang)));
      return vs.length > 0;
    };
    if (pick()) return resolve();
    speechSynthesis.addEventListener('voiceschanged', () => { pick(); resolve(); }, { once: true });
    setTimeout(resolve, 1500);
  });
}

export function voiceSource(): VoiceSource {
  if ((manifest && manifest.size) || local.size) return 'recorded';
  if (nativeTts) return 'native';
  if (webVoice) return /^ne/i.test(webVoice.lang) ? 'web-ne' : 'web-hi';
  return 'none';
}

/** True if *some* way of speaking Nepali is available. */
export function canSpeak(): boolean {
  return getState().voice && voiceSource() !== 'none';
}

/** Every new utterance bumps this, so a queued follow-up (e.g. the English half of a bilingual
 *  line) can tell it was interrupted and must not start. */
let gen = 0;
let speaking = 0;
function speakingChanged(delta: number) {
  speaking = Math.max(0, speaking + delta);
  window.dispatchEvent(new CustomEvent('akshar:speaking', { detail: speaking > 0 }));
}
async function tracked<T>(p: Promise<T>): Promise<T> {
  speakingChanged(1);
  try { return await p; } finally { speakingChanged(-1); }
}

export function stopSpeech(): void {
  gen++;
  currentAudio?.pause();
  currentAudio = null;
  try { speechSynthesis?.cancel(); } catch { /* */ }
  void (nativeTts ?? nativeEnglish)?.stop().catch(() => {});
}

/**
 * Speak Nepali text. `clip` is the id of a recorded file that says the same thing
 * (e.g. "letter-ka", "chant-ka", "word-ka"). Resolves when finished (or immediately if silent).
 */
export interface SpeakOpts { slow?: boolean }

export async function say(text: string, clip?: string, opts: SpeakOpts = {}): Promise<boolean> {
  if (!getState().voice) return false;
  await initSpeech();
  stopSpeech();
  return tracked(speakNepali(text, clip, opts));
}

async function speakNepali(text: string, clip?: string, opts: SpeakOpts = {}): Promise<boolean> {
  if (await playClip(clip, opts)) return true;

  if (nativeTts) {
    try {
      await nativeTts.speak({ text, lang: nativeLang, rate: opts.slow ? 0.45 : 0.85, pitch: 1.1, volume: 1, category: 'ambient' });
      return true;
    } catch { /* fall through */ }
  }

  if (webVoice && typeof speechSynthesis !== 'undefined') {
    const rate = opts.slow ? 0.45 : 0.8;
    if (await speakWeb(text, webVoice, webVoice.lang, rate)) return true;
    if (webVoiceLocal && webVoiceLocal !== webVoice) return speakWeb(text, webVoiceLocal, webVoiceLocal.lang, rate); // offline
  }
  return false;
}

/** Speak an English line (bilingual mode only). */
export async function sayEnglish(text: string, clip?: string, opts: SpeakOpts = {}): Promise<boolean> {
  if (!getState().voice) return false;
  await initSpeech();
  stopSpeech();
  return tracked(speakEnglish(text, clip, opts));
}

async function speakEnglish(text: string, clip?: string, opts: SpeakOpts = {}): Promise<boolean> {
  if (await playClip(clip, opts)) return true;
  if (nativeEnglish) {
    try { await nativeEnglish.speak({ text, lang: nativeEnglishLang, rate: opts.slow ? 0.5 : 0.95, pitch: 1.1, volume: 1, category: 'ambient' }); return true; } catch { /* fall through */ }
  }
  if (typeof speechSynthesis === 'undefined') return false;
  const rate = opts.slow ? 0.5 : 0.95;
  if (await speakWeb(text, englishVoice, 'en-GB', rate)) return true;
  return englishVoiceLocal && englishVoiceLocal !== englishVoice ? speakWeb(text, englishVoiceLocal, englishVoiceLocal.lang, rate) : false;
}

export type EnglishVoice = 'recorded' | 'uk' | 'other' | 'none';
/** Which English voice the ABC section will use (shown to parents: phonics should be UK English). */
export function englishVoiceSource(): EnglishVoice {
  if ([...local, ...(manifest ?? [])].some((c) => c.startsWith('en-s-'))) return 'recorded';
  if (nativeEnglish) return UK.test(nativeEnglishLang) ? 'uk' : 'other';
  if (englishVoice) return UK.test(englishVoice.lang) ? 'uk' : 'other';
  return 'none';
}

function speakWeb(text: string, voice: SpeechSynthesisVoice | null, lang: string, rate: number): Promise<boolean> {
  return new Promise((resolve) => {
    const u = new SpeechSynthesisUtterance(text);
    if (voice) u.voice = voice;
    u.lang = voice?.lang ?? lang;
    u.rate = rate;
    u.pitch = 1.1;
    let done = false;
    const finish = (ok: boolean) => { if (!done) { done = true; resolve(ok); } };
    u.onend = () => finish(true);
    // cancelled on purpose (stopSpeech) is not a failure: don't retry it with another voice
    u.onerror = (e) => finish(e.error === 'interrupted' || e.error === 'canceled');
    speechSynthesis.speak(u);
    // Some engines never fire onend; allow time proportional to the text length.
    setTimeout(() => finish(true), 2500 + text.length * 140);
  });
}

/**
 * Speak an instruction in the language Habre uses with this child (Parent zone → "Habre speaks"):
 *  - 'ne'   Nepali only;
 *  - 'both' Nepali, then English (unless something else started speaking in between);
 *  - 'en'   English only — for children abroad who don't understand spoken Nepali yet. Letters,
 *           words and stories stay Nepali (they use say()); only the *instructions* change.
 * Habre's lines play their recording when one exists (clip id found from the Nepali text).
 */
export async function instruct(t: { ne: string; en: string }, clip?: string, talkOverride?: Talk): Promise<unknown> {
  if (!getState().voice) return false;
  await initSpeech();
  stopSpeech();
  const my = gen;
  const talk = talkOverride ?? getState().talk;
  const neClip = clip ?? lineClip(t);
  const enClip = neClip ? `${neClip}-en` : undefined;
  if (talk === 'en') {
    const ok = await tracked(speakEnglish(t.en, enClip));
    // no English voice at all on this device: Nepali is better than silence
    return ok || my !== gen ? ok : tracked(speakNepali(t.ne, neClip));
  }
  const spokeNepali = await tracked(speakNepali(t.ne, neClip));
  if (talk !== 'both' || my !== gen) return spokeNepali;
  if (spokeNepali) await new Promise((r) => setTimeout(r, 250));
  if (my !== gen) return spokeNepali;
  return tracked(speakEnglish(t.en, enClip));
}

/** Play one recording by id (Voice Studio preview). */
export async function playRecording(id: string): Promise<boolean> {
  await initSpeech();
  stopSpeech();
  return tracked(playClip(id));
}

export function isSpeaking(): boolean { return speaking > 0; }

