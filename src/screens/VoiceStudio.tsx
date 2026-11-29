// आवाज स्टुडियो · Voice Studio (inside the Parent zone, behind the grown-up gate).
//
// Why it exists: text-to-speech cannot make a premium children's app. Most devices have no Nepali
// voice (a Hindi voice reads the Nepali), and no TTS can make clean phonics sounds. A real person
// must speak every letter, word and sound — this is where they do it, and where a family loads a
// professional voice artist's files.
//
// A session: the speaker sees the line, a pronunciation guide (IPA + how to say it), records with
// Space, hears it back at once, and moves on automatically. Takes are trimmed and levelled on the
// device and used in the app straight away. Export (web) → scripts/import-voices.mjs bundles them
// for every family; Import loads someone else's export (e.g. a voice artist's) on this device.

import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { Bi } from '../components/Bi';
import { CLIPS, CLIP_BY_ID, CLIP_GROUPS, clipLetter, type Clip, type ClipGroup } from '../data/clips';
import { UI, type T } from '../data/i18n';
import { NE_PRON } from '../data/pronunciation';
import { processRecording } from '../lib/audiotools';
import { canRecord, startRecording } from '../lib/recorder';
import { sfx } from '../lib/sfx';
import { playRecording, setLocalClip, stopSpeech } from '../lib/speech';
import { allLocal, clearLocal, deleteLocal, localIds, putLocal } from '../lib/voicebank';
import { makeZip, readZip } from '../lib/zip';
import { tr } from '../lib/util';

/** Long enough for a story page, short enough that a forgotten "stop" doesn't record a minute. */
const maxMs = (c: Clip) => Math.min(25000, Math.max(5000, c.text.length * 220));
/** Inside the Android app a browser-style download can't save a file (no Share/Filesystem plugin
 *  yet): recordings still play on that phone, and export happens from the web version. */
const inApp = () => !!(window as unknown as { Capacitor?: { isNativePlatform?: () => boolean } }).Capacitor?.isNativePlatform?.();
const AUDIO_TYPE: Record<string, string> = { wav: 'audio/wav', mp3: 'audio/mpeg', m4a: 'audio/mp4', ogg: 'audio/ogg', webm: 'audio/webm', flac: 'audio/flac' };

export function VoiceStudio({ onClose }: { onClose: () => void }) {
  const [have, setHave] = useState<Set<string>>(new Set());
  const [group, setGroup] = useState<ClipGroup>('habre');
  const clips = useMemo(() => CLIPS.filter((c) => c.group === group), [group]);
  const [curId, setCurId] = useState<string>(clips[0].id);
  const [phase, setPhase] = useState<'idle' | 'rec' | 'proc' | 'review'>('idle');
  const [level, setLevel] = useState(0);
  const [msg, setMsg] = useState<T | null>(null);
  const [autoNext, setAutoNext] = useState(true);
  const [confirmClear, setConfirmClear] = useState(false);
  const rec = useRef<{ stop: () => void } | null>(null);
  const reviewing = useRef(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const mic = canRecord(true);
  const cur = clips.find((c) => c.id === curId) ?? clips[0];
  const letterId = clipLetter(cur.id);
  const pron = letterId ? NE_PRON[letterId] : undefined;

  useEffect(() => { void localIds().then((ids) => setHave(new Set(ids))); return () => { rec.current?.stop(); reviewing.current = false; }; }, []);
  const firstTodo = (list: Clip[], h = have) => (list.find((c) => !h.has(c.id)) ?? list[0]).id;
  const pickGroup = (g: ClipGroup) => {
    if (phase !== 'idle') return;
    const list = CLIPS.filter((c) => c.group === g);
    setGroup(g); setCurId(firstTodo(list)); setMsg(null);
  };
  const step = (dir: 1 | -1, onlyTodo = false, h = have) => {
    const i = clips.indexOf(cur);
    const order = dir === 1 ? [...clips.slice(i + 1), ...clips.slice(0, i + 1)] : [...clips.slice(0, i).reverse(), ...clips.slice(i).reverse()];
    setCurId(((onlyTodo && order.find((c) => !h.has(c.id))) || order[0]).id);
    setMsg(null);
  };

  const record = async () => {
    if (phase === 'rec') { rec.current?.stop(); return; }
    if (phase !== 'idle') return;
    setMsg(null); stopSpeech(); sfx.tap();
    const clip = cur;
    try {
      const r = await startRecording({ maxMs: maxMs(clip), onLevel: setLevel, studio: true });
      rec.current = r;
      setPhase('rec');
      const raw = await r.done;
      rec.current = null;
      setPhase('proc');
      const p = await processRecording(raw);
      if (p.empty) { setMsg(UI.nothingHeard); setPhase('idle'); return; }
      await putLocal({ id: clip.id, blob: p.wav, ms: p.ms, at: Date.now() });
      setLocalClip(clip.id, true);
      const next = new Set(have).add(clip.id);
      setHave(next);
      const warn = p.clipped ? UI.tooLoud : p.tooQuiet ? UI.tooQuiet : null;
      setMsg(warn);
      setPhase('idle');
      await playRecording(clip.id); // hear it back at once
      // a clean take moves on by itself, so a speaker can read a whole list hands-free-ish
      if (!warn && autoNext && clipsRef.current.some((c) => !next.has(c.id))) step(1, true, next);
    } catch {
      rec.current = null;
      setMsg(UI.studioNoMic); setPhase('idle');
    }
  };
  const clipsRef = useRef(clips);
  clipsRef.current = clips;

  const remove = async () => {
    await deleteLocal(cur.id);
    setLocalClip(cur.id, false);
    const n = new Set(have); n.delete(cur.id); setHave(n);
  };

  /** Listen to every recorded line in this group, in order — the quality check before export. */
  const review = async () => {
    if (phase === 'review') { reviewing.current = false; stopSpeech(); setPhase('idle'); return; }
    if (phase !== 'idle') return;
    reviewing.current = true; setPhase('review');
    for (const c of clips) {
      if (!reviewing.current) break;
      if (!have.has(c.id)) continue;
      setCurId(c.id);
      await playRecording(c.id);
      await new Promise((r) => setTimeout(r, 350));
    }
    reviewing.current = false; setPhase('idle');
  };

  const exportZip = async () => {
    const all = await allLocal();
    if (!all.length) return;
    const ext = (b: Blob) => Object.entries(AUDIO_TYPE).find(([, t]) => t === b.type)?.[0] ?? 'wav';
    const files = await Promise.all(all.map(async (c) => ({ name: `${c.id}.${ext(c.blob)}`, data: new Uint8Array(await c.blob.arrayBuffer()) })));
    const manifest = { app: 'akshar-yatra', made: new Date().toISOString(), clips: all.map((c) => c.id).sort() };
    files.push({ name: 'manifest.json', data: new TextEncoder().encode(JSON.stringify(manifest, null, 2)) });
    const url = URL.createObjectURL(new Blob([makeZip(files)], { type: 'application/zip' }));
    const a = document.createElement('a');
    a.href = url; a.download = `akshar-yatra-voices-${manifest.made.slice(0, 10)}.zip`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };

  /** Load a zip of recordings (a voice artist's, or another device's export) into this device. */
  const importZip = async (file: File) => {
    try {
      const entries = await readZip(await file.arrayBuffer());
      const next = new Set(have);
      let n = 0;
      for (const e of entries) {
        const m = /([^/]+)\.([a-z0-9]+)$/i.exec(e.name);
        if (!m || !CLIP_BY_ID[m[1]] || !AUDIO_TYPE[m[2].toLowerCase()]) continue;
        const data = new Uint8Array(e.data); // own buffer for the Blob
        await putLocal({ id: m[1], blob: new Blob([data], { type: AUDIO_TYPE[m[2].toLowerCase()] }), ms: 0, at: Date.now() });
        setLocalClip(m[1], true);
        next.add(m[1]); n++;
      }
      setHave(next);
      setMsg({ ne: `${n} रेकर्डिङ थपियो।`, en: `${n} recordings added.` });
    } catch {
      setMsg({ ne: 'यो फाइल खोल्न सकिएन (.zip चाहिन्छ)।', en: "Couldn't open that file (a .zip is needed)." });
    }
  };

  // Keyboard for a recording session at a laptop: Space record/stop · → next · ← back · P play
  const keys = useRef<(e: KeyboardEvent) => void>(() => {});
  keys.current = (e: KeyboardEvent) => {
    const t = e.target as HTMLElement;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA')) return;
    if (e.code === 'Space') { e.preventDefault(); void record(); }
    else if (phase !== 'idle') return;
    else if (e.key === 'ArrowRight' || e.key === 'Enter') { e.preventDefault(); step(1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); step(-1); }
    else if (e.key.toLowerCase() === 'p' && have.has(cur.id)) void playRecording(cur.id);
  };
  useEffect(() => {
    const h = (e: KeyboardEvent) => keys.current(e);
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, []);

  const clearAll = async () => {
    const ids = await localIds();
    await clearLocal();
    ids.forEach((id) => setLocalClip(id, false));
    setHave(new Set()); setConfirmClear(false);
  };

  const groupInfo = CLIP_GROUPS.find((g) => g.id === group)!;
  const count = (g: ClipGroup) => CLIPS.filter((c) => c.group === g && have.has(c.id)).length;
  const total = (g: ClipGroup) => CLIPS.filter((c) => c.group === g).length;

  return (
    <div class="studio">
      <div class="studio-head">
        <button class="btn white" onClick={() => { rec.current?.stop(); reviewing.current = false; stopSpeech(); onClose(); }}>← {tr(UI.parents)}</button>
        <h3>🎙️ {tr(UI.studio)}</h3>
      </div>
      <p class="studio-intro card">{tr(UI.studioIntro)}</p>
      {!mic && <p class="studio-warn card">{tr(UI.studioNoMic)}</p>}

      <div class="studio-tabs" role="tablist">
        {CLIP_GROUPS.map((g) => (
          <button key={g.id} role="tab" aria-selected={g.id === group} class={`studio-tab ${g.id === group ? 'on' : ''} ${count(g.id) === total(g.id) ? 'full' : ''}`} onClick={() => pickGroup(g.id)}>
            <span>{g.voice === 'en' ? '🇬🇧' : '🇳🇵'} {tr(g.title)}</span>
            <small>{count(g.id)}/{total(g.id)}</small>
          </button>
        ))}
      </div>

      <div class={`studio-card card phase-${phase}`} data-clip={cur.id}>
        <p class="studio-who">{groupInfo.voice === 'en' ? `🇬🇧 ${tr(UI.ukVoiceTip)}` : `🇳🇵 ${tr(UI.neVoiceTip)}`} · {clips.indexOf(cur) + 1}/{clips.length}{have.has(cur.id) ? ` · ✓ ${tr(UI.recorded)}` : ''}</p>
        <p class={`studio-text ${cur.voice === 'ne' ? 'deva' : ''}`} lang={cur.voice === 'ne' ? 'ne' : 'en'}>{cur.text}</p>
        {pron && (
          <div class="studio-pron">
            <span class="sp-ipa">/{pron.ipa}/</span>
            <span class="sp-tip"><span class="deva" lang="ne">{pron.tip.ne}</span><small>{pron.tip.en}</small></span>
          </div>
        )}
        <p class="studio-note">{cur.note}</p>
        <div class="studio-btns">
          <button class={`rec-btn ${phase}`} disabled={!mic || phase === 'proc' || phase === 'review'} onClick={() => void record()} style={{ '--lvl': String(level) } as never}
            aria-label={phase === 'rec' ? UI.stop.en : UI.record.en}>
            <span class="rec-dot" />
            <b>{tr(phase === 'rec' ? UI.stop : have.has(cur.id) ? UI.redo : UI.record)}</b>
          </button>
          {have.has(cur.id) && phase === 'idle' && (
            <>
              <button class="btn sky round" aria-label="play" onClick={() => void playRecording(cur.id)}>▶</button>
              <button class="btn white round" aria-label="delete" onClick={() => void remove()}>🗑</button>
            </>
          )}
          <button class="btn white" disabled={phase !== 'idle'} onClick={() => step(1)}>{tr(UI.skip)} →</button>
        </div>
        {msg && <p class="studio-msg"><Bi t={msg} /></p>}
        <div class="studio-opts">
          <label><input type="checkbox" checked={autoNext} onChange={(e) => setAutoNext((e.target as HTMLInputElement).checked)} /> {tr(UI.autoNext)}</label>
          <button class="btn white" disabled={count(group) === 0 || (phase !== 'idle' && phase !== 'review')} onClick={() => void review()}>{phase === 'review' ? '■' : '▶▶'} {tr(UI.reviewAll)}</button>
          <small class="pz-hint studio-keys">⌨️ Space · → · ← · P</small>
        </div>
      </div>

      <div class="studio-list">
        {clips.map((c) => (
          <button key={c.id} class={`studio-row ${c.id === cur.id ? 'on' : ''} ${have.has(c.id) ? 'done' : ''}`} onClick={() => { if (phase === 'idle') { setCurId(c.id); setMsg(null); } }}>
            <span class="sr-mark">{have.has(c.id) ? '✓' : '○'}</span>
            <span class={`sr-text ${c.voice === 'ne' ? 'deva' : ''}`} lang={c.voice === 'ne' ? 'ne' : 'en'}>{c.text}</span>
          </button>
        ))}
      </div>

      <div class="studio-foot card">
        {inApp()
          ? <small class="pz-hint">{tr(UI.exportInApp)}</small>
          : <button class="btn sky" disabled={have.size === 0} onClick={() => void exportZip()}>⬇️ {tr(UI.exportZip)} ({have.size})</button>}
        <small class="pz-hint">{tr(UI.exportHint)}</small>
        <button class="btn white" onClick={() => fileInput.current?.click()}>⬆️ {tr(UI.importZip)}</button>
        <input ref={fileInput} type="file" accept=".zip,application/zip" hidden onChange={(e) => { const f = (e.target as HTMLInputElement).files?.[0]; if (f) void importZip(f); (e.target as HTMLInputElement).value = ''; }} />
        <small class="pz-hint">{tr(UI.importHint)}</small>
        {!confirmClear
          ? <button class="btn white" disabled={have.size === 0} onClick={() => setConfirmClear(true)}>{tr(UI.deleteAll)}</button>
          : <button class="btn crimson" onClick={() => void clearAll()}>✓ {tr(UI.deleteAll)}?</button>}
      </div>
    </div>
  );
}
