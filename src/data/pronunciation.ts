// How each Nepali letter should be SAID when it is recorded: IPA for linguists and a plain direction
// for the speaker, in Nepali and English. Shown on every letter line in the Voice Studio and in the
// recording script, and listed for a Nepali teacher to check (docs/CONTENT_REVIEW.md §11).
//
// Letter names are said the way children recite the chart: consonants with the inherent अ
// (क = "kʌ"). Sources: Khatiwada, "Nepali" (Journal of the IPA, 2009); nepalilanguage.org.
// Where everyday speech differs from school recitation (श ष स, च छ ज झ, ण, व) the note says so.

import type { T } from './i18n.ts';

export interface Pron { ipa: string; tip: T }

const P = (ipa: string, ne: string, en: string): Pron => ({ ipa, tip: { ne, en } });
const NO_PUFF = { ne: 'हावाको झोक्का नआओस् (हत्केला मुखअगाडि राखेर जाँच्नुहोस्)।', en: 'no puff of air (check with a palm in front of the mouth).' };
const PUFF = { ne: 'बलियो हावाको झोक्कासँग।', en: 'with a strong puff of air.' };
const BREATHY = { ne: 'घाँटी गुन्जिन्छ र हावा पनि आउँछ — "ग" होइन, "घ"।', en: 'the throat buzzes AND breath comes out (breathy).' };

export const NE_PRON: Record<string, Pron> = {
  // vowels
  a: P('ʌ', 'छोटो, खुकुलो "अ"।', 'Short, relaxed "uh", like the u in "cup".'),
  aa: P('a', 'खुला "आ", अ भन्दा अलि लामो।', 'Open "aa" as in "father", a little longer than अ.'),
  i: P('i', '"इ" — ई जस्तै सुनिन्छ।', '"ee" as in "see". Sounds the same as ई.'),
  ii: P('i', 'इ जस्तै सुनिन्छ; फरक लेख्दा मात्र।', 'Same sound as इ; only the spelling is long.'),
  u: P('u', '"उ" — ऊ जस्तै सुनिन्छ।', '"oo" as in "food". Sounds the same as ऊ.'),
  uu: P('u', 'उ जस्तै सुनिन्छ; फरक लेख्दा मात्र।', 'Same sound as उ; only the spelling is long.'),
  ri: P('ri', '"रि" भनेर।', 'Said "ri" (रि).'),
  e: P('e', 'सफा "ए", अन्त्यमा "इ" नमिलाउने।', 'A pure "e" as in "café", with no "ee" glide at the end.'),
  ai: P('ʌi', '"अइ" जोडिएर।', '"ai": अ gliding into इ, as in "my".'),
  o: P('o', 'सफा "ओ", अन्त्यमा "उ" नमिलाउने।', 'A pure "o", with no "oo" glide at the end.'),
  au: P('ʌu', '"अउ" जोडिएर।', '"au": अ gliding into उ, as in "now".'),
  am: P('ʌm ~ ʌ̃', 'वर्णमाला भनेझैं "अम्" — नाकबाट।', 'As children recite it: "am", with the sound going through the nose.'),
  ah: P('ʌɦ', 'वर्णमाला भनेझैं "अह्" — अन्त्यमा हल्का सास।', 'As children recite it: "ah" with a soft breath at the end.'),
  // throat
  ka: P('kʌ', `"क" — ${NO_PUFF.ne}`, `"kuh" — ${NO_PUFF.en}`),
  kha: P('kʰʌ', `"ख" — ${PUFF.ne}`, `"kuh" ${PUFF.en}`),
  ga: P('ɡʌ', '"ग" — घाँटी गुन्जिन्छ, हावा आउँदैन।', '"guh": the throat buzzes, no puff.'),
  gha: P('ɡʱʌ', `"घ" — ${BREATHY.ne}`, `"guh" where ${BREATHY.en} Not "ga".`),
  nga: P('ŋʌ', '"ङ" — sing को "ng" अनि अ। "न" होइन।', 'The "ng" of "sing", then अ. Never "na".'),
  // palate (in everyday Nepali this row is said further forward: "ts", "dz")
  cha: P('t͡sʌ', '"च" — नेपालीमा प्रायः "त्स" जस्तो, अङ्ग्रेजी "cha" भन्दा नरम।', 'Usually "tsuh" in Nepali, softer than English "cha".'),
  chha: P('t͡sʰʌ', `"छ" — "त्स" ${PUFF.ne}`, `"tsuh" ${PUFF.en}`),
  ja: P('d͡zʌ', '"ज" — प्रायः "द्ज" जस्तो, अङ्ग्रेजी "ja" भन्दा नरम।', 'Usually "dzuh", softer than English "ja".'),
  jha: P('d͡zʱʌ', `"झ" — "द्ज" अनि ${BREATHY.ne}`, `"dzuh" where ${BREATHY.en}`),
  nya: P('ɲʌ', '"ञ" — canyon को "ny" जस्तो। "न" होइन।', '"ny" as in "canyon", then अ. Not "na".'),
  // tongue curled back
  tta: P('ʈʌ', '"ट" — जिब्रो पछाडि फर्काएर तालुमा छोएर। त भन्दा कडा।', 'Tongue tip curled back to the roof of the mouth. Harder than त.'),
  ttha: P('ʈʰʌ', `"ठ" — ट जस्तै, ${PUFF.ne}`, `Like ट, ${PUFF.en}`),
  dda: P('ɖʌ', '"ड" — जिब्रो फर्काएर, घाँटी गुन्जिन्छ।', 'Tongue curled back; the throat buzzes.'),
  ddha: P('ɖʱʌ', `"ढ" — ड जस्तै, ${BREATHY.ne}`, `Like ड, where ${BREATHY.en}`),
  nna: P('ɳʌ', '"ण" — वर्णमालामा जिब्रो फर्काएर भनिन्छ (बोलीमा प्रायः न जस्तो)।', 'In the chart, said with the tongue curled back (in everyday words it often sounds like न).'),
  // teeth
  ta: P('t̪ʌ', '"त" — जिब्रोको टुप्पो माथिल्लो दाँतमा। अङ्ग्रेजी t भन्दा नरम।', 'Tongue tip ON the back of the top teeth. Softer than English t.'),
  tha: P('t̪ʰʌ', `"थ" — त जस्तै, ${PUFF.ne} (अङ्ग्रेजी "th" होइन)`, `Like त, ${PUFF.en} Not English "th".`),
  da: P('d̪ʌ', '"द" — जिब्रो दाँतमा, घाँटी गुन्जिन्छ।', 'Tongue on the teeth; the throat buzzes.'),
  dha: P('d̪ʱʌ', `"ध" — द जस्तै, ${BREATHY.ne}`, `Like द, where ${BREATHY.en}`),
  na: P('nʌ', '"न"।', '"nuh".'),
  // lips
  pa: P('pʌ', `"प" — ${NO_PUFF.ne}`, `"puh" — ${NO_PUFF.en}`),
  pha: P('pʰʌ', `"फ" — ${PUFF.ne} ("फ" लाई "f" नबनाउने)`, `"puh" ${PUFF.en} Don't turn it into "f".`),
  ba: P('bʌ', '"ब"।', '"buh".'),
  bha: P('bʱʌ', `"भ" — ${BREATHY.ne} (बात र भातको फरक)`, `"buh" where ${BREATHY.en} (the difference between बात and भात).`),
  ma: P('mʌ', '"म"।', '"muh".'),
  // the rest
  ya: P('jʌ', '"य"।', '"yuh".'),
  ra: P('rʌ', '"र" — जिब्रोको टुप्पोले एक पटक छिटो छुने।', 'One quick tap of the tongue tip.'),
  la: P('lʌ', '"ल"।', '"luh".'),
  wa: P('wʌ', '"व" — गोलो ओठले "व"।', '"wuh" with rounded lips.'),
  sha: P('sʌ', '"श" — बोलीमा स जस्तै। नामका लागि आफ्नो विद्यालयमा भनिने तरिका (जस्तै "तालव्य श")।', 'Sounds like स in speech. For the letter\'s NAME, use the way your school recites it (e.g. "talabya sha").'),
  ssa: P('sʌ', '"ष" — बोलीमा स जस्तै। नामका लागि विद्यालयको तरिका (जस्तै "मूर्धन्य ष")।', 'Sounds like स in speech. For the NAME, use the school recitation (e.g. "murdhanya sha").'),
  sa: P('sʌ', '"स" (जस्तै "दन्त्य स")।', '"suh" (recited e.g. "dantya sa").'),
  ha: P('ɦʌ', '"ह" — सास मिसिएको, घाँटी गुन्जिने "ह"।', 'A breathy "huh" with the throat buzzing.'),
  ksha: P('t͡sʰjʌ', '"क्ष" — नेपालीमा "छ्य" (क्षमा = छ्यमा)।', 'Nepali says "chhya" (क्षमा = "chhyama"), not "ksha".'),
  tra: P('t̪rʌ', '"त्र" — त अनि र एकैसाथ।', 'त and र together: "truh" (tongue on the teeth, then a tap).'),
  gya: P('ɡjʌ', '"ज्ञ" — नेपालीमा "ग्य" (ज्ञान = ग्यान)।', 'Nepali says "gya" (ज्ञान = "gyaan").'),
};
