"""O'zbek lotin yozuvidan kirillga avtomatik o'girish (Accept-Language: uz-Cyrl).

Frontenddagi nusxasi: web/src/i18n/translit.ts — qoidalarni o'zgartirsangiz, ikkalasini ham yangilang.
"""

import re

APOS = "'’‘ʻʼ`"
VOWELS = "aeiou"

SINGLE = {
    "a": "а", "b": "б", "c": "ц", "d": "д", "f": "ф", "g": "г", "h": "ҳ", "i": "и", "j": "ж",
    "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "p": "п", "q": "қ", "r": "р", "s": "с",
    "t": "т", "u": "у", "v": "в", "w": "в", "x": "х", "y": "й", "z": "з",
}

# Qoidaga bo'ysunmaydigan so'z o'zaklari (qo'shimchalar bilan ham ishlaydi)
EXCEPTIONS = [
    ("sentabr", "сентябр"),
    ("oktabr", "октябр"),
    ("kompyuter", "компьютер"),
    ("backend", "бэкенд"),
    ("firewall", "файрвол"),
    ("rayon", "район"),
]
WHOLE = {"ch": "чо", "sh": "ша", "ya": "як"}
KEEP = {"email", "ios", "android", "apk", "google", "telegram", "pwa", "id", "url", "http", "https",
        "example", "com", "gmail", "ok"}

WORD = re.compile(r"[A-Za-z]+(?:['’‘ʻʼ`][A-Za-z]+)*(?:(?<=[oOgG])['’‘ʻʼ`])?")


def _is_letter(c: str) -> bool:
    return c.isascii() and c.isalpha()


def _apply_case(src: str, out: str) -> str:
    if len(src) > 1 and src.isupper():
        return out.upper()
    if src[0].isupper():
        return out[0].upper() + out[1:]
    return out


def _word(w: str, after: str = "") -> str:
    lower = w.lower()
    if not after:
        if lower in KEEP:
            return w
        if lower in WHOLE:
            return _apply_case(w, WHOLE[lower])
        for stem, cyr in EXCEPTIONS:
            if lower.startswith(stem):
                rest = w[len(stem):]
                if rest[:1] and rest[0] in APOS:
                    rest = rest[1:]
                return _apply_case(w[: len(stem)], cyr) + (_word(rest, stem[-1]) if rest else "")

    out = []
    i = 0
    n_len = len(w)
    while i < n_len:
        c = w[i]
        l = c.lower()
        nxt = w[i + 1].lower() if i + 1 < n_len else ""
        up = c != l
        prev_raw = w[i - 1] if i > 0 else after

        def emit(cyr: str, src_len: int) -> None:
            out.append(cyr.upper() if up else cyr)

        if c in APOS:
            if prev_raw.lower() == "s" and nxt == "h":
                i += 1
                continue
            if i > 0 and _is_letter(w[i - 1]) and i + 1 < n_len and _is_letter(w[i + 1]):
                out.append("ъ")
            else:
                out.append(c)
            i += 1
            continue
        nxt_is_apos = i + 1 < n_len and w[i + 1] in APOS
        if l == "o" and nxt_is_apos:
            emit("ў", 2); i += 2; continue
        if l == "g" and nxt_is_apos:
            emit("ғ", 2); i += 2; continue
        if l == "s" and nxt == "h":
            emit("ш", 2); i += 2; continue
        if l == "c" and nxt == "h":
            emit("ч", 2); i += 2; continue
        if l == "t" and nxt == "s" and re.match(r"tsi(ya|on)", lower[i:]):
            emit("ц", 2); i += 2; continue
        if l == "y":
            after_o_apos = i + 2 < n_len and w[i + 2] in APOS
            pair = {"u": "ю", "a": "я", "e": "е"}
            if nxt == "o" and not after_o_apos:
                emit("ё", 2); i += 2; continue
            if nxt in pair:
                emit(pair[nxt], 2); i += 2; continue
        if l == "e":
            prev = prev_raw.lower()
            emit("э" if not prev or prev in VOWELS else "е", 1)
            i += 1
            continue
        out.append((SINGLE[l].upper() if up else SINGLE[l]) if l in SINGLE else c)
        i += 1
    return "".join(out)


def _plain(text: str) -> str:
    def repl(m: re.Match) -> str:
        w, start, end = m.group(0), m.start(), m.end()
        nxt = text[end:end + 3]
        if (start > 0 and text[start - 1] == ".") or (nxt[:1] == "." and _is_letter(nxt[1:2] or " ")) or nxt == "://":
            return w
        return _word(w)

    return WORD.sub(repl, text)


def to_cyrillic(text: str) -> str:
    """Matnni kirillga o'giradi; {o'zgaruvchi} qismlari tegilmaydi."""
    parts = re.split(r"(\{[^}]*\})", text)
    return "".join(p if i % 2 else _plain(p) for i, p in enumerate(parts))
