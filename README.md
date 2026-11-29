# अक्षर यात्रा · Akshar Yatra

नेपाली अक्षर, शब्द, कथा र संस्कृति — साना नानीहरूका लागि, नेपालमा र विदेशमा।

A Nepali-first app and website for children **under 6**, in Nepal and abroad, to grow up with their
language: letters, first words, numbers, stories, music and Nepal itself. Your guide is **Habre (हाब्रे)**,
a red panda in a Dhaka topi. Since v0.4 it also teaches **how Nepali and English sounds are made**.

**Web first, Android second, one codebase:** a Preact + TypeScript web app, wrapped for Android with
Capacitor so it runs fully offline.

| | |
|---|---|
| 📖 Design document | [`docs/GAME_DESIGN.md`](docs/GAME_DESIGN.md): audience, learning goals, activities, rewards, art, roadmap, a critique of the brief, the v0.2 audit (§0b) and the v0.4 phonics decisions (§0d) |
| 👄 Phonics research | [`docs/PHONICS_RESEARCH.md`](docs/PHONICS_RESEARCH.md): what Jolly Phonics, Google Read Along and ELSA do, what we adopted and rejected, Nepali-specific findings, sources |
| 🤖 Android | [`docs/ANDROID.md`](docs/ANDROID.md): build, publish, what is Android-specific |
| 🎙️ Audio | [`docs/AUDIO.md`](docs/AUDIO.md) + [`docs/recording-script.csv`](docs/recording-script.csv): 897 lines in priority order (Nepali and UK English voices), recordable in the app's Voice Studio |
| 🎤 Voice casting | [`docs/VOICE_CASTING.md`](docs/VOICE_CASTING.md): who should voice the app, how to run the session, specs |
| ✅ Content review | [`docs/CONTENT_REVIEW.md`](docs/CONTENT_REVIEW.md): every word and fact, as a checklist for a Nepali teacher |

## v0.5.1 — getting real voices
- **🌐 Hosted web app** on GitHub Pages (`.github/workflows/pages.yml`), the place to open the Voice
  Studio on any phone or laptop (the mic needs HTTPS).
- **🎙️ Studio for a real recording session:** every letter line shows how to say it (IPA plus a
  direction in Nepali and English, `src/data/pronunciation.ts`). Space records, a clean take moves
  on by itself, ▶▶ plays a whole tab back, and ⬆️ loads a voice artist's zip on any device.
- **Who should speak:** [`docs/VOICE_CASTING.md`](docs/VOICE_CASTING.md), the brief for hiring a
  Nepali voice and a UK phonics voice, with session plan and specs.
- Until then, the app picks the most natural voice each device has (Edge "Natural", Apple
  "Enhanced", Google voices) and falls back to an offline voice when there's no internet.

## What's new in v0.5
- **🎙️ Voice Studio (Parent zone).** Record a grandparent's or parent's voice line by line. Takes are
  trimmed and levelled on the device and used in the app straight away. Export them as a zip, and
  `scripts/import-voices.mjs` bundles them for everyone. The same 897-line list is a script for a
  professional voice artist.
- **No wrong phonics sounds.** Text-to-speech can't say a pure /t/. Without a recording, the sound
  button plays the key word instead, and the three games that need pure sounds show 🎙️ until they're
  recorded (about 5 minutes for all 26).
- **Habre speaks your child's language.** A grown-up picks नेपाली, नेपाली + English or English once.
  Only the instructions change: letters, words and stories stay Nepali.
- **A hand shows what to do.** If a child hesitates, a 👆 mimes the next step. Explanations for
  adults are folded under 👪.

## v0.4
- **ध्वनि (Sounds) — मुखको नक्सा:** the वर्ग table as a living mouth map. Tap a letter: the head lights up
  where it is made, a 🕯️ flame blows for महाप्राण, a 🐝 buzzes for घोष, 👃 for नासिक्य. Every letter lesson
  links to it.
- **ए बी सी (English phonics):** 26 letters in 5 Jolly-Phonics-style groups (s a t p i n first), each with
  its *sound* before its name, a key word, an action, IPA and its Nepali "sound friend" (m = म, t ≈ ट).
- **जोडेर पढौं (Blending):** slide a finger along the arrow and the sounds run together into a word.
  Onset + rime for ages 3–4, every sound for 5–6; Nepali blends by अक्षर.
- **कान खोलेर सुन (Minimal pairs):** बात/भात, दाल/डाल, तीन/टिन; fan/van, sheep/ship, pen/pan. Habre
  names the difference after each answer.
- **आवाज खोज and ध्वनि साथी:** find the picture that starts with a sound; match English sounds to Nepali
  ones, and see which sounds exist in only one language.
- **मेरो आवाज (Say it too):** record 2 seconds and hear yourself next to Habre, on-device only. No
  pronunciation "scores": speech recognition is unreliable for under-6s (see the research doc).
  Parents can turn the mic off.
- **🐢 Slow** button wherever a sound plays.
- **UK English:** English is spoken with a UK voice wherever the device has one; the Parent zone
  shows whether it does, and the recording script is written for a UK speaker ("zed", short *a* as in *apple*).
- **Fixed:** the बाह्रखरी listening game no longer asks children to hear ि vs ी (they sound the same).

## Also in the app (v0.1–v0.3)
- **Nepali first, for every family:** Nepali text is always shown and spoken first. The "नेपाली +
  English" mode adds a small English line and spoken translation for families abroad.
- **Made for ages 3–6:** Habre asks each child's age once, and every game adapts (2 choices at 3, 4 at 6;
  counting to 3 vs to 10; gentler tracing for little hands).
- **शब्द (Words):** 48 first words (family, kind words, food, animals, colours, body), each spoken, with
  a listening game. These are the words that let children abroad talk to their grandparents.
- **अङ्क (Numbers):** numerals १–१० with count-along and a tap-to-count game.
- **कथा (Stories):** 6 narrated picture stories: the Kathmandu Valley legend, the Buddha, Everest 1953,
  Dashain, Tihar and our flag.
- **खेल (Play):** play मादल, डम्फू, बाँसुरी and a temple घण्टी, and colour the flag, a Danfe, लालीगुराँस and
  a pagoda (artwork is saved).
- **For parents:** an optional daily play limit (Habre gets sleepy), gentle menu music, and a
  progress report for each child.
- **Journey (यात्रा):** 71 stops across Terai → Pahad → Himal. Each letter gets a 3-step lesson: look &
  listen, trace with your finger (scored), find it.
- **4 mini-games:** Listen & pick, Picture match, Balloon pop, Memory pairs. They mix in the child's
  weakest letters for review and use look-alike letters (घ/ध, ब/व, भ/म) as distractors.
- **My Nepal (मेरो नेपाल):** a tappable map of the 7 provinces on the official 2020 (चुच्चे) boundary;
  flip-card decks on national symbols, festivals and nature; a spoken picture quiz.
- **बाह्रखरी:** an explorer for all 36 consonants × 12 vowel forms (`क + ◌ि = कि`, spoken), plus a
  vowel-sign game: reading rounds pair the signs children confuse in spelling (ि/ी, ु/ू); listening
  rounds only offer signs that really sound different.
- **Today's practice:** spaced review built from each child's weakest letters (no streaks, no guilt).
- **Players:** up to 4 siblings on one phone, each with an animal avatar and separate progress, chosen
  on a start screen that also unlocks sound so Habre's greeting is heard.
- **Sticker book** (37 stickers, each with a fact), **Letters** grid for free exploration, and a gated
  **Parent zone** with players, a per-letter mastery heat-map for each child, and settings (Nepali/English
  instructions, voice, romanisation, unlock all).
- Works on 360 px phones through to tablets, which get the whole UI scaled up.
- Nepali-correct letter forms (Noto Sans Devanagari with `lang="ne"`), synthesised sound effects, and
  speech that falls back from recorded audio to native TTS to browser TTS. No ads, no tracking, works
  offline.

## Play it
**Web:** https://udeep-dotcom.github.io/Power/ (redeployed on every push to the app branch; see `docs/ANDROID.md` → Web hosting).
**Android:** the debug APK from the latest "Build web + Android" run (artifact `akshar-yatra-debug-apk`).

## Run it
```bash
npm ci
npm run dev            # http://localhost:5173
npm test               # 238 unit tests (content, phonics data, trace scoring, saves/players, age levels, Nepali-first)
npm run test:e2e       # 34 Playwright end-to-end tests against the production build (incl. a fake mic)
npm run build          # dist/ (PWA)
npm run build:single   # dist-single/index.html — one self-contained file to share
npm run android:sync   # build + copy into android/ (then open in Android Studio)
```

Regenerate the derived files after editing content:
```bash
npm run gen                              # emoji subset + map paths
node scripts/gen-content-review.ts       # docs/CONTENT_REVIEW.md
node scripts/gen-recording-script.ts     # docs/recording-script.csv
node scripts/import-voices.mjs <zip>     # bundle recorded voices into public/audio/
```

## Credits
- Emoji graphics: [Twemoji](https://github.com/jdecked/twemoji), © Twitter/X and contributors, CC-BY 4.0
- Province boundaries: official 2020 map of Nepal via [`nepali-geo-pro-max`](https://www.npmjs.com/package/nepali-geo-pro-max) (MIT)
- Fonts: Noto Sans Devanagari and Baloo 2 (SIL Open Font License 1.1)

---
*This repository hosts several unrelated projects, each on its own branch (see `main`). This branch
holds Akshar Yatra.*
