# Voice casting brief: who speaks in अक्षर यात्रा

**Why this matters most.** Children copy exactly what they hear. A robotic voice, or a letter said
slightly wrong, is what they will learn. Every premium children's app uses recorded human voices.
Text-to-speech is only a stand-in until recordings exist.

The app is ready for real voices. Every line has a fixed id, and the full script is
[`recording-script.csv`](recording-script.csv): 897 lines, each with the voice, priority, text and
direction. The in-app **Voice Studio** (Parent zone → 🎙️) can run the whole session. A take plays
in the app the moment it's recorded.

---

## The two voices

### 1. Nepali voice: Habre, letters, words, stories
- **Who:** a native speaker of standard Nepali (as on Radio Nepal or children's TV). They should be
  warm, smiling and unhurried, and good with young children. A primary-school teacher who also
  narrates, an FM presenter, or a children's storyteller are all good fits. One voice for everything,
  so Habre stays one character.
- **Pronunciation:** school-standard. Every letter line in the studio shows a pronunciation guide
  (IPA and a plain direction, from `src/data/pronunciation.ts`):
  - aspirated letters get a real puff (ख, फ, भ);
  - retroflex letters are curled back (ट ड ण);
  - ङ is "ng", never "na";
  - क्ष is "chhya" and ज्ञ is "gya", as Nepali speakers say them;
  - for श ष स, use the school recitation for the letter *names* (e.g. "तालव्य श"), because in
    speech all three sound like स.
- **Lines:** 299 priority-1 lines: Habre's 37 lines, the 49 letters × 3 (name, example word, chant),
  48 words, 10 numbers and 31 story pages. That's about **2–2½ hours** in the studio with retakes.
  Optional: 432 बाह्रखरी syllables (about 1½ hours) and 30 sound-game words.

### 2. UK English voice: phonics sounds, English words, Habre in English
- **Who:** a native speaker of standard Southern British English who **knows synthetic phonics**.
  A UK primary or EYFS teacher trained in Jolly Phonics, Read Write Inc. or Little Wandle is ideal,
  because pure phonics sounds are a skill most voice actors don't have. A warm, clear adult voice
  works best; a child's voice can be charming but is harder to keep consistent.
- **Pronunciation:**
  - **Pure sounds with no "uh":** "sss" not "suh", "mmm" not "muh".
  - **Stop sounds** (t p k b d g) as short and crisp as possible.
  - **Short vowels:** *a* as in *apple* (not the *ah* of *father*), *o* as in *hot*.
  - **UK letter names:** "zed" and "aitch".
- **Lines:** 26 letter sounds (the most important lines in the English half), plus 146 English
  words, rimes, Habre's lines and story pages. That's about **1–1½ hours**.

---

## Session specs
- A quiet, soft-furnished room (a wardrobe full of clothes beats a bare room). Phone or USB mic
  about 20 cm away, slightly to one side of the mouth.
- **One line per take,** about half a second of silence before and after. The studio trims and
  levels each take automatically.
- Speak each line as if to a 4-year-old sitting beside you: warm and slightly slow, but natural.
- Record each voice in one sitting if possible, so the voice stays the same.
- For a professional studio's own files: mono WAV or MP3, 44.1 or 48 kHz, each file named by its
  `clip_id` (e.g. `letter-ka.wav`, `en-s-t.wav`). Then either:
  - **Load them** in the Voice Studio (⬆️ "Load recordings (.zip)"), or
  - **bundle them for every family:** `node scripts/import-voices.mjs <zip or folder>`.

## Running the session in the Voice Studio
1. Open the web app at its GitHub Pages address on a laptop (with a good USB mic) or a phone. Go
   to the Parent zone, then 🎙️ Voice Studio.
2. Pick a tab: Habre's lines, Letters, English sounds…
3. **Space** records and stops; the take plays back at once. A clean take moves on to the next
   line by itself. **← / →** move between lines, **P** replays.
4. **▶▶ Play all** at the end of each tab is the quality check. Redo anything that sounds off.
5. **⬇️ Export (.zip)** and send it to whoever builds the app, or use
   `scripts/import-voices.mjs` yourself, then commit `public/audio/`. The next deploy ships the
   voices to every family.

## Before you pay for a session: a 10-minute test
Ask each candidate to record the same 10 lines: क ख ग घ ङ, the `en-s` sounds for s, a and t,
Habre's hello, and one story page. Then:
- Play them to two or three children aged 3 to 6. Choose the voice the children lean in to.
- Ask a Nepali teacher to check the letters against the pronunciation guide.

## Rights
Get a simple written agreement: the recordings may be used in the app on all platforms, in
perpetuity, with or without credit as the artist prefers. Credit them in the Parent zone if they
agree.
