#!/usr/bin/env python3
"""One rule for typed names and passwords, so students can type them any way they like.

"Masha", "masha", "MASHA", " Masha ", "Маша" all become "masha"; "Aslı" / "Asli" become "asli";
"Ali Can" / "alican" become "alican". Digits (4-digit codes) are kept as they are.

Must match normPw() in src/password-template.html and norm() on the landing page (build_site.py).
Used by build.sh (`python3 pwnorm.py "Masha"` prints masha), refresh_fixfile.py, sync_board.py, build_site.py.
"""
import re, sys, unicodedata

CYR = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i",
       "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
       "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y",
       "ь": "", "э": "e", "ю": "yu", "я": "ya"}


def norm_pw(s):
    s = s.lower().replace("ı", "i")
    s = "".join(CYR.get(c, c) for c in s)
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s)


if __name__ == "__main__":
    print(norm_pw(sys.argv[1]))
