# Android app

The Android app is the same web game wrapped with **Capacitor 8**. The built web files are bundled
inside the APK, so the app works **fully offline**.

## What is Android-specific

| Concern | How it is handled | Where |
|---|---|---|
| Nepali speech | Android WebView has **no** `speechSynthesis`, so the app calls the phone's native TTS via `@capacitor-community/text-to-speech`, asking for `ne-NP` and falling back to `hi-IN` | `src/lib/speech.ts` |
| Hardware back button | Steps back inside the app; on the home screen it minimises instead of quitting | `src/lib/native.ts` |
| Progress safety | Saved to `localStorage` **and** `@capacitor/preferences`, because the OS can evict WebView storage | `src/lib/store.ts` |
| Haptics | `@capacitor/haptics` (falls back to `navigator.vibrate`) | `src/lib/util.ts` |
| Splash screen | `@capacitor/splash-screen`, hidden after the first render | `capacitor.config.ts`, `src/lib/native.ts` |
| Edge-to-edge / system bars | Capacitor 8 `SystemBars` with `insetsHandling: 'css'` (dark icons on our light sky). On WebView ≥ 140 the page draws under the bars and receives correct insets; on older WebViews Capacitor pads the WebView natively. CSS reads `var(--safe-area-inset-*, env(safe-area-inset-*))`, which is right in both cases. **Don't add `@capacitor/status-bar` overlay calls**: v0.1 did, and it fights this mechanism. | `capacitor.config.ts`, `src/styles/global.css` |
| Old WebViews | The build targets Chrome / WebView 88+. Below that, a bilingual "please update Android System WebView" screen is shown instead of a broken game. | `src/lib/compat.ts`, `vite.config.ts` |
| Tablets | The whole UI scales up (1–1.7×) so school tablets don't show a tiny phone layout. | `src/lib/scale.ts` |
| Orientation | Portrait (Android 16+ ignores this on tablets, by design) | `android/app/src/main/AndroidManifest.xml` |
| Icons and splash | Generated from `assets/*.png` with `npx capacitor-assets generate --android` | `assets/` |

Minimum Android version: **7.0 (API 24)**. Target: API 36.

## Build an APK

### Option A: GitHub Actions (no setup)
Every push runs `.github/workflows/build.yml`, which uploads **`akshar-yatra-debug-apk`** as a workflow
artifact. Download it, copy it to a phone, and install it (you'll need to allow "install unknown apps").

### Option B: Locally
Requirements: Node 22+, JDK 21, Android Studio (or the Android SDK command-line tools).

```bash
npm ci
npm run android:sync        # vite build + npx cap sync android
npm run android:open        # opens Android Studio → Run ▶ on a device/emulator
# or, headless:
cd android && ./gradlew assembleDebug
# → android/app/build/outputs/apk/debug/app-debug.apk
```

After changing web code, run `npm run android:sync` again before rebuilding.

## Before publishing to Google Play

1. **Change `appId`** in `capacitor.config.ts` (currently `np.aksharyatra.app`) to a domain you own, then
   run `npx cap sync`. Also update `applicationId` in `android/app/build.gradle`.
2. Create a **release keystore** (never commit it) and configure `signingConfigs` in Gradle, or use Play
   App Signing.
3. Bump `versionCode` and `versionName` in `android/app/build.gradle` for every release.
4. Enrol in **Designed for Families**: target age groups **"5 and under"** and **"6–8"** (and parents).
   No ads SDKs. The Data safety form is "No data collected". The parent zone is already behind an adult
   gate.
5. **Microphone (v0.4).** `RECORD_AUDIO` and `MODIFY_AUDIO_SETTINGS` are declared for the "say it too"
   (मेरो आवाज) practice. Capacitor's WebView asks for the runtime permission the first time a child taps
   🎤. Audio is recorded into memory, played back once and discarded. It is never written to storage or
   sent anywhere, and the mic is released after each 2-second clip. Parents can switch it off in the
   Parent zone, and then the mic buttons disappear. **Before submitting,** re-check Google Play's
   current Families policy on microphone use in child-directed apps, and describe the feature in the
   listing and privacy policy. If the review objects, ship with `mic: false` as the default (one line
   in `src/lib/store.ts`) or remove the two permissions; the app works fully without them.
   The **Voice Studio** (v0.5) also uses the mic, behind the parent gate. Its recordings stay in the
   app's storage on that phone. Exporting them needs `@capacitor/share` + `@capacitor/filesystem`
   (not added yet), so for now families export from the web version.
6. **Test TTS on a real low-end device.** Google's TTS engine includes Nepali, but the voice data may
   need downloading (Settings → System → Languages → Text-to-speech). The Parent zone shows which voice
   source is active and has a "Test voice" button. Recorded audio (see `AUDIO.md`) removes this
   dependency entirely.
7. Optional: the app makes no network requests, so the `INTERNET` permission could be removed from the
   manifest to show "no internet access" on the Play listing. **Test thoroughly on devices first.**

## Verification status

- ✅ The web build passes 29 Playwright end-to-end tests (every screen, every game played to the end, mic record-and-playback with a fake microphone)
  and was checked at 360×640, 390×844 and 768×1024.
- ✅ The Android project was generated and synced (5 plugins, after removing `@capacitor/status-bar`), and
  icons and splash screens were generated.
- ✅ **The debug APK compiles in CI** (since v0.4.1; every earlier run failed before Gradle because
  `setup-android` asked for the removed `tools` package). Download it from the run's
  `akshar-yatra-debug-apk` artifact.
- ⏳ **Not yet installed on a real phone.** Check on a low-end device: Nepali and UK English TTS, the
  microphone permission prompt, the back button and edge-to-edge insets.

## Web hosting (GitHub Pages)

`.github/workflows/pages.yml` builds the PWA and publishes it to
**https://udeep-dotcom.github.io/Power/** on every push to the app branch (after the unit tests).
One-time setup by a repository admin (a workflow is not allowed to do it itself):
1. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
2. **Settings → Environments → github-pages → Deployment branches and tags:** add the app branch
   (`ccr-a87e6944-4h6eze`), or allow all branches. By default only the default branch may deploy.
3. **Actions → "Deploy web app to GitHub Pages" → Run workflow** (or push any commit).

The site is public. It collects nothing: progress and Voice Studio recordings stay in each
visitor's browser.
