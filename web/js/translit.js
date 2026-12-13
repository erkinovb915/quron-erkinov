// O'zbek kirill → lotin transliteratsiyasi (Muhammad Sodiq tarjimasi kirillda keladi)
const MAP = {
  а: "a", б: "b", в: "v", г: "g", ғ: "gʻ", д: "d", ё: "yo", ж: "j", з: "z", и: "i", й: "y",
  к: "k", қ: "q", л: "l", м: "m", н: "n", о: "o", ў: "oʻ", п: "p", р: "r", с: "s", т: "t",
  у: "u", ф: "f", х: "x", ҳ: "h", ч: "ch", ш: "sh", щ: "sh", ъ: "ʼ", ь: "", ы: "i", э: "e",
  ю: "yu", я: "ya", ц: "s",
};
const VOWELS = "аеёиоуўэюяaeiou";
const isUpper = (c) => c !== c.toLowerCase();
const isLetter = (c) => !!c && c.toLowerCase() !== c.toUpperCase();

export function cyrToLat(text) {
  if (!text) return "";
  let out = "";
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    const low = ch.toLowerCase();
    let rep;
    if (low === "е") {
      const prev = (text[i - 1] || "").toLowerCase();
      rep = !isLetter(prev) || VOWELS.includes(prev) || prev === "ъ" || prev === "ь" ? "ye" : "e";
    } else if (low === "ц") {
      const prev = (text[i - 1] || "").toLowerCase();
      rep = VOWELS.includes(prev) ? "ts" : "s";
    } else if (low in MAP) {
      rep = MAP[low];
    } else {
      out += ch;
      continue;
    }
    if (isUpper(ch) && rep) {
      const next = text[i + 1];
      const wordUpper = next && isLetter(next) && isUpper(next);
      rep = wordUpper ? rep.toUpperCase() : rep[0].toUpperCase() + rep.slice(1);
    }
    out += rep;
  }
  return out;
}

// ---- Arabcha oyatning o'qilishi (talaffuz) ----
// Manba: api.alquran.cloud "en.transliteration" (inglizcha imlo) → o'zbek lotin alifbosi
// Masalan: "Bismillaahir Rahmaanir Raheem" → "Bismillahir Rahmanir Rahiym"
export function readingUz(src) {
  if (!src) return "";
  let s = " " + String(src).replace(/\r/g, "").replace(/\s+/g, " ").trim() + " ";
  s = s.replace(/(^|[\s-])ly(y)/g, "$1Iy$2"); // manbadagi "lyyaaka" xatosi
  s = s.replace(/([\s-])A(ll)aa?h/g, "$1A$2oh");                  // Allaah, Allah → Alloh
  s = s.replace(/([aAuU]l[\s-]?)laah/g, "$1loh");               // huwal laahu → huval lohu
  const rules = [
    [/kh/g, "x"], [/Kh/g, "X"], [/gh/g, "gʻ"], [/Gh/g, "Gʻ"],
    [/th/g, "s"], [/Th/g, "S"], [/dh/g, "z"], [/Dh/g, "Z"], [/zh/g, "z"],
    [/e{2,}/g, "iy"], [/Ee+/g, "Iy"], [/oo/g, "u"], [/Oo/g, "U"],
    [/a{2,}/g, "a"], [/A[aA]+/g, "A"], [/i{2,}/g, "iy"], [/u{2,}/g, "u"],
    [/ai/g, "ay"], [/au/g, "av"],
    [/w/g, "v"], [/W/g, "V"],
    [/['`ʻ’‘]/g, "ʼ"], [/ʼ(?=gʻ)|(?<=g)ʼ/g, "ʻ"],
    [/;/g, ","],
  ];
  for (const [re, rep] of rules) s = s.replace(re, rep);
  s = s.replace(/gʼ/g, "gʻ").replace(/Gʼ/g, "Gʻ");
  s = s.trim();
  return s ? s[0].toUpperCase() + s.slice(1) : s;
}

// Rus tilidagi foydalanuvchilar uchun — xuddi shu o'qilish kirill harflarida
const RU = [
  ["shsh", "шш"], ["sh", "ш"], ["Sh", "Ш"], ["gʻ", "г"], ["Gʻ", "Г"], ["ya", "я"], ["Ya", "Я"], ["yu", "ю"], ["Yu", "Ю"],
  ["iy", "ий"], ["j", "дж"], ["J", "Дж"],
];
const RU1 = { a: "а", b: "б", d: "д", e: "е", f: "ф", g: "г", h: "х", x: "х", i: "и", k: "к", l: "л", m: "м", n: "н",
  o: "о", p: "п", q: "к", r: "р", s: "с", t: "т", u: "у", v: "в", y: "й", z: "з", c: "к" };
export function readingRu(uzLatin) {
  let s = uzLatin || "";
  for (const [a, b] of RU) s = s.split(a).join(b);
  return s.replace(/[A-Za-z]/g, (c) => {
    const r = RU1[c.toLowerCase()];
    return r ? (c === c.toLowerCase() ? r : r.toUpperCase()) : c;
  });
}
