#!/usr/bin/env python3
"""Let a locked page open with more than one password ("Beatriz|Oscar" in build.sh: either name works).

The page is locked with the first password as usual. This adds one extra encrypted copy of the page per
extra password into the locked file's `altConfigs` (src/password-template.html tries each), so no password
is ever stored in plain text.

Usage: python3 alt_passwords.py exercises/NAME.html src/exercises/NAME.html "Oscar" ["Other" ...]
"""
import glob, json, os, re, subprocess, sys, tempfile
from pwnorm import norm_pw

out, src, alts = sys.argv[1], sys.argv[2], [a for a in sys.argv[3:] if a.strip()]
cfgs = []
with tempfile.TemporaryDirectory() as tmp:
    for i, alt in enumerate(alts):
        d = f"{tmp}/{i}"
        subprocess.run(["npx", "staticrypt", src, "--password", norm_pw(alt), "-d", d, "--remember", "0", "--short",
                        "-t", "src/password-template.html"], check=True, stdout=subprocess.DEVNULL)
        f = glob.glob(f"{d}/*.html")[0]
        cfgs.append(json.loads(re.search(r"staticryptConfig = (\{.*?\});", open(f, encoding="utf-8").read()).group(1)))
s = open(out, encoding="utf-8").read()
assert "[] /*REE_ALT*/" in s, "src/password-template.html is missing the REE_ALT hook"
open(out, "w", encoding="utf-8").write(s.replace("[] /*REE_ALT*/", json.dumps(cfgs), 1))
