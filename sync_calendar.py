#!/usr/bin/env python3
"""sync_calendar.py: make each student page's "Next class" match Bianca's Google Calendar.
Usage: python3 sync_calendar.py events.json [preply.json ...] [--apply]
events.json = list of {"summary": "<calendar title>", "start": "2026-11-23T12:00:00-07:00"} (Claude pulls these from Google Calendar).
For every student found in the calendar, next_class = the earliest event that has not started yet. Students not in the list are left alone.
Those students get calendar_sync=true, so sync_board.py stops overwriting their next_class from the board (the calendar wins)."""
import json, os, sys, datetime, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
# calendar title -> site student id(s). Anything not listed here is skipped (e.g. "Dan (visit)", "Romanian Class").
TITLES = {"h&m": ["hm"], "oscar and beatriz": ["bo"], "beatriz and oscar": ["bo"]}
NO_NEXT = set()  # students whose page must not show a next class (none right now: Beatriz & Oscar do show theirs)


def norm(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower().strip()) if not unicodedata.combining(c)).replace("ı", "i")


def raw_day(start):
    return start[:10]  # the lesson's date in Bianca's calendar


def main():
    apply = "--apply" in sys.argv
    events = []  # one or more files: the main calendar AND the "Preply Schedule" calendar (Preply lessons live there)
    for path in [a for a in sys.argv[1:] if not a.startswith("--")]:
        ev = json.load(open(path))
        if isinstance(ev, dict):  # the raw Google Calendar export (what the calendar tool saves): keep title + start of live events
            ev = [{"summary": e.get("summary", ""), "start": e["start"].get("dateTime") or e["start"].get("date"),
                   "end": (e.get("end") or {}).get("dateTime")}
                  for e in ev["events"] if e.get("status") != "cancelled"]
        events += ev
    students = json.load(open(f"{ROOT}/private/students.json"))
    by_id = {s["id"]: s for s in students}
    # Bianca (Nov 27, 2026): ANY event with a student's name anywhere in its title counts ("Anton", "Preply: Roberto", "Class with Olga"),
    # Preply students included. Whole words only, so "Hannah" is not "Anna" and "Andreea" is not "Andre". A pair member's name = the pair's page.
    import re as _re
    pair_of = {m: s["id"] for s in students for m in s.get("members", [])}
    # "calendar_names": other names a student goes by in the calendar (Roberto is "Carlos" on Preply)
    # Days: "calendar_days" limits every match for that student, "calendar_names_days" only the matches on their other names.
    # Masha takes lessons on her brother Anton's Preply account: "Anton" on a weekday = Anton, on a weekend = Masha (Bianca, Nov 27, 2026).
    live = [s for s in students if not s.get("members") and not s.get("offboarded") and s["id"] != "sm"]
    pats = [(_re.compile(r"(?<![a-z0-9])" + _re.escape(norm(n)) + r"(?![a-z0-9])"), s, n != s["name"])
            for s in live for n in [s["name"]] + s.get("calendar_names", [])]

    def day_ok(rule, start):
        if not rule:
            return True
        wknd = datetime.date.fromisoformat(start[:10]).weekday() >= 5
        return wknd if rule == "weekend" else not wknd

    def match(title, start):
        key = norm(title)
        if key in TITLES:
            return TITLES[key]
        ids = [pair_of.get(s["id"], s["id"]) for pat, s, alias in pats if pat.search(key)
               and day_ok(s.get("calendar_days"), start) and (not alias or day_ok(s.get("calendar_names_days"), start))]
        return sorted(set(ids))
    now = datetime.datetime.now(datetime.timezone.utc)
    best, booked, upcoming, held = {}, {}, {}, {}
    horizon = now + datetime.timedelta(days=28)
    for e in events:
        if "T" not in (e.get("start") or ""):
            continue  # all-day events (holidays, reminders) are never classes
        if "?" in (e.get("summary") or ""):  # "Dasha?" = not confirmed yet (Bianca, Dec 7, 2026): not a class until the ? goes
            print(f"  (skipped unconfirmed event '{e['summary']}' on {e['start'][:10]})"); continue
        if _re.search(r"\bprep(?!ly)|\bhomework\b", norm(e.get("summary") or "")):  # reminders like "Laura is Prepped" or "Georgiana homework - build + send" are not classes (Dec 9, 2026)
            print(f"  (skipped reminder '{e['summary']}' on {e['start'][:10]})"); continue
        ids = match(e["summary"], e["start"])
        if not ids:
            print(f"  (skipped calendar event '{e['summary']}': no matching student)"); continue
        when = datetime.datetime.fromisoformat(e["start"])
        if when <= now:
            for i in ids:  # a class in the calendar that has started = held (Bianca: not in the calendar = canceled, unpaid)
                held.setdefault(i, set()).add(raw_day(e["start"]))
            continue
        for i in ids:
            if when <= horizon:
                booked.setdefault(i, set()).add(raw_day(e["start"]))
                upcoming.setdefault(i, set()).add(e["start"])
            if i not in best or when < best[i][0]:
                best[i] = (when, e["start"], e.get("end"))
    n = 0
    for i, (when, raw, end) in sorted(best.items()):
        targets = [by_id[i]] + [by_id[m] for m in by_id[i].get("members", [])]
        for t in targets:
            if i in NO_NEXT:
                continue
            if t.get("next_class") != raw:
                print(f"  {t['name']}: {t.get('next_class')}  ->  {raw}"); n += 1
                t["next_class"] = raw
            t["calendar_sync"] = True
            if end:  # length of the next lesson in minutes, for the Add to calendar button
                mins = int((datetime.datetime.fromisoformat(end) - datetime.datetime.fromisoformat(raw)).total_seconds() // 60)
                if t.get("next_minutes") != mins:
                    t["next_minutes"] = mins; n += 1
        for t in targets:
            new = sorted(booked.get(i, ()))
            # A booked class that has now been held leaves the calendar window; keep it as owed unless it's already paid
            # (Nov 30, 2026: Paula's Nov 23 and Laura's Nov 24 classes vanished from their pages this way).
            # Only if the calendar still shows it (Dec 7, 2026): a class deleted from the calendar was canceled and is not charged.
            pay = t.get("payment")
            if pay and pay.get("status") != "via" and (pay.get("paid_dates") or pay.get("owed_dates") or pay.get("payments")):
                today = datetime.date.today().isoformat()
                for d in t.get("booked_dates") or []:
                    if d not in new and d <= today and d in held.get(i, ()) and d not in pay.get("paid_dates", []) and d not in pay.get("owed_dates", []) and d not in pay.get("free_dates", []):
                        pay.setdefault("owed_dates", []).append(d); pay["owed_dates"].sort(); pay["status"] = "due"
                        print(f"  {t['name']}: class on {d} held, not paid yet -> owed"); n += 1
            if t.get("booked_dates") != new:
                t["booked_dates"] = new; n += 1
            up = [] if i in NO_NEXT else sorted(upcoming.get(i, ()), key=datetime.datetime.fromisoformat)
            if t.get("upcoming_classes") != up:  # every class in the next 28 days: the page shows the next one by itself
                t["upcoming_classes"] = up; n += 1
    # A calendar-synced student with no future class left in the calendar: clear the stale list, so the page stops
    # promising classes that were cancelled (Dec 7, 2026: Olga's page still showed Dec 7/14/21 after they were removed).
    for s in students:
        if s.get("calendar_sync") and s["id"] not in best and pair_of.get(s["id"]) not in best and not s.get("members") and s["id"] != "sm":
            if s.get("upcoming_classes") or s.get("booked_dates"):
                print(f"  {s['name']}: no classes left in the calendar, cleared the upcoming list"); n += 1
                s["upcoming_classes"], s["booked_dates"] = [], []
    if not n:
        print("  site already matches the calendar")
    if not apply:
        print("(dry run: add --apply to write and rebuild)"); return
    json.dump(students, open(f"{ROOT}/private/students.json", "w"), indent=2, ensure_ascii=False)
    open(f"{ROOT}/private/students.json", "a").write("\n")
    subprocess.run([sys.executable, f"{ROOT}/build_site.py"], check=True)


if __name__ == "__main__":
    main()
