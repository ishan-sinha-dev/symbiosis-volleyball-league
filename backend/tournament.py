"""Tournament logic: round-robin fixtures, schedule, standings and the IPL-style playoff graph. Pure functions on a plain dict, no web code."""
import datetime

# league points: +matchWin per match won, +setWin per set won, setLoss (negative) per set lost, byeLoss (negative) for the team that loses to a bye; setsToWin = sets needed to win a league match (2 = best of 3)
# knockouts: koSets = sets needed per playoff match (3 = best of 5); *SetPoints are the points each set is played to (shown on the Format page only)
DEFAULTS = {"matchWin": 2, "setWin": 1, "setLoss": -1, "byeLoss": -5, "setsToWin": 2, "leagueSetPoints": 15, "knockoutSetPoints": 25,
            "koSets": {"q1": 3, "elim": 2, "q2": 3, "final": 3}, "format": "ipl"}
# playoff match -> later matches that depend on its winner/loser
DEPENDS = {"q1": ["q2", "final"], "elim": ["q2", "final"], "q2": ["final"], "final": []}
# playoff formats the admin can pick: the knockout matches each one plays and how many teams qualify.
# "ipl" = Qualifier 1, Eliminator, Qualifier 2, Final (top 4); "semis" = two semi-finals (reusing q1/elim) and a Final (top 4); "final" = top 2 play the Final
FORMATS = {"ipl": (["q1", "elim", "q2", "final"], 4), "semis": (["q1", "elim", "final"], 4), "final": (["final"], 2)}


def fmt(T, n):
    """The format in force for n teams: the admin's choice, or a straight Final when there are too few teams for it."""
    f = T["settings"].get("format", "ipl")
    return f if f in FORMATS and n >= 4 else "final"


def _n(T):
    return len({t for m in T["matches"] for t in (m["a"], m["b"])})


def active(T, n=None):
    return FORMATS[fmt(T, n or _n(T))][0]


def new():
    return {"settings": {**DEFAULTS, "koSets": dict(DEFAULTS["koSets"])}, "matches": [], "playoffs": {}, "schedule": {}, "order": [], "potm": {}, "live": {}, "sets": {}, "endedAt": None}


def upgrade(T):
    """Fill in anything a state saved by an older version is missing."""
    T.setdefault("schedule", {})
    T.setdefault("potm", {})
    T.setdefault("live", {})  # match key -> {"sets": [[a, b], ...] finished sets (points), "cur": [a, b] set in progress}
    T.setdefault("sets", {})  # match key -> the set scores of a finished live-scored match
    T.setdefault("order", [m["id"] for m in T.get("matches", [])])
    T.setdefault("endedAt", None)  # when the admin ended the tournament (seconds since 1970), or None while it is open
    saved = T.get("settings", {})
    if saved.get("byeLoss") == -2:  # the first version of this rule used -2; it is -5 now (saved states are moved over once)
        saved["byeLoss"] = -5
    T["settings"] = {**DEFAULTS, **saved, "koSets": {**DEFAULTS["koSets"], **saved.get("koSets", {})}}
    return T


def fixtures(ids):
    """Single round robin by the circle method: every pair once, each team plays once per round."""
    teams, out = list(ids), []
    if len(teams) % 2:
        teams.append(None)
    n = len(teams)
    for r in range(n - 1):
        for i in range(n // 2):
            a, b = teams[i], teams[n - 1 - i]
            if a and b:
                out.append({"id": f"L{len(out) + 1}", "round": r + 1, "a": a, "b": b, "sa": None, "sb": None})
        teams = [teams[0]] + [teams[-1]] + teams[1:-1]
    return out


def standings(T, ids):
    s = T["settings"]
    rows = {i: {"team": i, "p": 0, "w": 0, "l": 0, "sw": 0, "sl": 0, "bl": 0} for i in ids}
    for m in T["matches"]:
        if m["sa"] is None:
            continue
        for me, got, lost in ((m["a"], m["sa"], m["sb"]), (m["b"], m["sb"], m["sa"])):
            r = rows[me]
            r["p"] += 1
            if not m.get("bye"):  # a bye is a win without sets: match-win points only
                r["sw"] += got
                r["sl"] += lost
            r["w" if got > lost else "l"] += 1
            r["bl"] += bool(m.get("bye")) and got < lost  # lost to a bye
    for r in rows.values():
        r["diff"] = r["sw"] - r["sl"]
        r["pts"] = s["matchWin"] * r["w"] + s["setWin"] * r["sw"] + s["setLoss"] * r["sl"] + s["byeLoss"] * r["bl"]
    order = {i: k for k, i in enumerate(ids)}
    # tie-breaks: points, matches won, set difference, sets won, then team order
    return sorted(rows.values(), key=lambda r: (-r["pts"], -r["w"], -r["diff"], -r["sw"], order[r["team"]]))


def numbered(T):
    """League matches in play order with their match number: scheduled matches by date/time, then the unscheduled ones in fixture order.
    Numbers are never stored, so swapping two matches renumbers everything by itself."""
    pos = {k: i for i, k in enumerate(T.get("order", []))}
    when = lambda m: T["schedule"].get(m["id"], {}).get("when", "")
    ordered = sorted(T["matches"], key=lambda m: (not when(m), when(m), pos.get(m["id"], 10**6)))
    return [{**m, "no": i + 1} for i, m in enumerate(ordered)]


def league_done(T):
    return bool(T["matches"]) and all(m["sa"] is not None for m in T["matches"])


def _seeds(T, ids):
    st = standings(T, ids)
    k = FORMATS[fmt(T, len(ids))][1]
    return tuple(r["team"] for r in st[:k]) if league_done(T) and len(st) >= k else None


def playoffs(T, ids, live=False):
    """The playoff graph. live=True (display only) fills the slots from the current table while the league is still running,
    marked provisional: those teams cannot be given results until the league is finished."""
    f = fmt(T, len(ids))
    k = FORMATS[f][1]
    top = _seeds(T, ids)
    prov = False
    if not top and live and any(m["sa"] is not None for m in T["matches"]) and len(ids) >= k:
        top, prov = tuple(r["team"] for r in standings(T, ids)[:k]), True
    top = top or (None,) * k
    res = T["playoffs"]

    def node(key, label, a, b, la, lb):
        r = res.get(key) or {}
        sa, sb = r.get("sa"), r.get("sb")
        win = lose = None
        if a and b and sa is not None and not prov:
            win, lose = (a, b) if sa > sb else (b, a)
        return {"setsToWin": T["settings"]["koSets"][key], "key": key, "label": label, "a": a, "b": b, "aLabel": la, "bLabel": lb, "sa": sa, "sb": sb, "winner": win, "loser": lose, "provisional": prov}

    if f == "final":
        return [node("final", "Final", top[0], top[1], "1st in table", "2nd in table")]
    if f == "semis":
        q1 = node("q1", "Semi-final 1", top[0], top[3], "1st in table", "4th in table")
        el = node("elim", "Semi-final 2", top[1], top[2], "2nd in table", "3rd in table")
        return [q1, el, node("final", "Final", q1["winner"], el["winner"], "Winner of Semi-final 1", "Winner of Semi-final 2")]
    q1 = node("q1", "Qualifier 1", top[0], top[1], "1st in table", "2nd in table")
    el = node("elim", "Eliminator", top[2], top[3], "3rd in table", "4th in table")
    q2 = node("q2", "Qualifier 2", q1["loser"], el["winner"], "Loser of Qualifier 1", "Winner of Eliminator")
    fi = node("final", "Final", q1["winner"], q2["winner"], "Winner of Qualifier 1", "Winner of Qualifier 2")
    return [q1, el, q2, fi]


def _score(T, sa, sb, n=None):
    try:
        sa, sb = int(sa), int(sb)
    except (TypeError, ValueError):
        raise ValueError("Scores must be whole numbers")
    n = n or T["settings"]["setsToWin"]
    if not (0 <= min(sa, sb) < n and max(sa, sb) == n):
        raise ValueError(f"A match is first to {n} sets: the winner has {n}, the other team fewer (for example {n}-0 or {n}-{n - 1})")
    return sa, sb


def set_result(T, ids, key, sa, sb):
    if key in DEPENDS and key not in active(T, len(ids)):
        raise ValueError("That match is not part of the chosen format")
    sa, sb = _score(T, sa, sb, T["settings"]["koSets"][key] if key in DEPENDS else None)
    T["live"].pop(key, None)  # a typed result replaces any live scoring and old set scores
    T["sets"].pop(key, None)
    if key in DEPENDS:
        node = next(n for n in playoffs(T, ids) if n["key"] == key)
        if not (node["a"] and node["b"]):
            raise ValueError("The teams for this match are not decided yet")
        old = node["winner"]
        T["playoffs"][key] = {"sa": sa, "sb": sb}
        if old and old != (node["a"] if sa > sb else node["b"]):  # winner changed -> later matches are no longer valid
            for d in DEPENDS[key]:
                T["playoffs"].pop(d, None)
        return
    m = next((x for x in T["matches"] if x["id"] == key), None)
    if not m:
        raise ValueError("No such match")
    before = _seeds(T, ids)
    m["sa"], m["sb"] = sa, sb
    m.pop("bye", None)  # a typed result replaces a bye
    if _seeds(T, ids) != before:  # the qualifying teams changed -> playoff results no longer apply
        T["playoffs"].clear()


def set_bye(T, ids, key, side):
    """Bye: the team on `side` ('a' or 'b') wins this league match without playing. It earns the match-win points only (no set points
    for either team); the other team gets a loss and no set penalty. Replaces any earlier result."""
    if side not in ("a", "b"):
        raise ValueError("Say which team gets the bye")
    if key in DEPENDS:
        raise ValueError("A bye is only for league matches")
    n = T["settings"]["setsToWin"]
    set_result(T, ids, key, n if side == "a" else 0, n if side == "b" else 0)
    next(x for x in T["matches"] if x["id"] == key)["bye"] = True


def clear_result(T, ids, key):
    T["sets"].pop(key, None)
    if key in DEPENDS:
        T["playoffs"].pop(key, None)
        for d in DEPENDS[key]:
            T["playoffs"].pop(d, None)
        return
    m = next((x for x in T["matches"] if x["id"] == key), None)
    if not m:
        raise ValueError("No such match")
    m["sa"] = m["sb"] = None
    m.pop("bye", None)
    T["playoffs"].clear()


FORMAT = "%Y-%m-%dT%H:%M"


def set_schedule(T, key, when, court=""):
    """Date/time (and optional court) for one match; key is a league match id or a playoff key. Empty values clear it."""
    if key not in DEPENDS and not any(m["id"] == key for m in T["matches"]):
        raise ValueError("No such match")
    when, court = (when or "").strip(), (court or "").strip()[:40]
    if when:
        try:
            datetime.datetime.strptime(when, FORMAT)
        except ValueError:
            raise ValueError("Pick a valid date and time")
    if when or court:
        T["schedule"][key] = {"when": when, "court": court}
    else:
        T["schedule"].pop(key, None)


def auto_schedule(T, date, time, gap, per_day, playoffs=False):
    """Fill league matches in order: per_day matches a day, the first at `time`, then every `gap` minutes. Courts are kept.
    playoffs=True: the four playoff matches (Qualifier 1, Eliminator, Qualifier 2, Final) continue the same sequence.
    playoffs={"date", "time", "gap"}: they are scheduled separately, e.g. all knockouts on one afternoon."""
    try:
        start = datetime.datetime.strptime(f"{date}T{time}", FORMAT)
        gap, per_day = int(gap), int(per_day)
    except (TypeError, ValueError):
        raise ValueError("Enter a start date, a start time, minutes between matches and matches per day")
    if not T["matches"]:
        raise ValueError("Create the fixtures first")
    if not (1 <= gap <= 600 and 1 <= per_day <= 50):
        raise ValueError("Minutes between matches must be 1-600 and matches per day 1-50")
    def put(k, when):
        T["schedule"][k] = {"when": when.strftime(FORMAT), "court": T["schedule"].get(k, {}).get("court", "")}

    keys = [m["id"] for m in numbered(T)] + (active(T) if playoffs is True else [])
    for i, k in enumerate(keys):
        put(k, start + datetime.timedelta(days=i // per_day, minutes=(i % per_day) * gap))
    if isinstance(playoffs, dict):  # knockouts on their own day/time: Qualifier 1, Eliminator, Qualifier 2, Final one after another
        try:
            p0 = datetime.datetime.strptime(f"{playoffs['date']}T{playoffs['time']}", FORMAT)
            gaps = [int(x) for x in str(playoffs["gap"]).split(",")]
        except (KeyError, TypeError, ValueError):
            raise ValueError("Enter the knockout date, start time and minutes between knockout matches")
        ks = active(T)
        if len(gaps) == 1:
            gaps *= max(len(ks) - 1, 1)
        elif len(gaps) > len(ks) - 1 >= 1:  # a longer list written for a bigger format: keep the gaps that apply
            gaps = gaps[:len(ks) - 1]
        if len(gaps) != max(len(ks) - 1, 1) or not all(1 <= g <= 600 for g in gaps):
            raise ValueError(f"Minutes between knockout matches: one number, or {len(ks) - 1} separated by commas (1-600 each)" if len(ks) > 1 else "Minutes between knockout matches must be 1-600")
        when = p0
        for i, k in enumerate(ks):  # a gap is the time from one knockout's start to the next
            put(k, when)
            when += datetime.timedelta(minutes=gaps[i] if i < len(gaps) else 0)


def _known(T, key):
    if key not in DEPENDS and not any(m["id"] == key for m in T["matches"]):
        raise ValueError("No such match")


def shift_schedule(T, key, minutes, cascade=False):
    """Move one match by +/- minutes, or (cascade) that match and every scheduled match at or after it, e.g. a rain delay."""
    _known(T, key)
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        raise ValueError("Minutes must be a whole number")
    if not minutes or abs(minutes) > 30 * 1440:
        raise ValueError("Move by between 1 minute and 30 days")
    base = T["schedule"].get(key, {}).get("when")
    if not base:
        raise ValueError("Give this match a date and time first")
    keys = [k for k, v in T["schedule"].items() if v.get("when") and v["when"] >= base] if cascade else [key]
    for k in keys:
        v = T["schedule"][k]
        v["when"] = (datetime.datetime.strptime(v["when"], FORMAT) + datetime.timedelta(minutes=minutes)).strftime(FORMAT)
    return len(keys)


def swap_schedule(T, a, b):
    """Swap two matches: they trade date/time/court and their place in the play order, so match numbers follow the swap.
    Two undated league matches can be swapped too (that only changes their order). Knockout matches only trade their slot."""
    _known(T, a)
    _known(T, b)
    if a == b:
        raise ValueError("Pick a different match to swap with")
    both_league = a not in DEPENDS and b not in DEPENDS
    sa, sb = T["schedule"].pop(a, None), T["schedule"].pop(b, None)
    if not sa and not sb and not both_league:
        raise ValueError("Neither match has a date yet")
    if sb:
        T["schedule"][a] = sb
    if sa:
        T["schedule"][b] = sa
    if both_league:
        o = T["order"]
        if a in o and b in o:
            i, j = o.index(a), o.index(b)
            o[i], o[j] = o[j], o[i]


def pull_forward(T, date, count, gap, until, close_gap=True):
    """Day finished early? Move the next unplayed league matches from later days into the spare time at the end of `date`.
    Slots follow the last match of that day, `gap` minutes apart, and every moved match must end by `until`.
    close_gap: the matches left on the day they came from move up so that day starts at its usual time again."""
    try:
        end = datetime.datetime.strptime(f"{date}T{until}", FORMAT)
        count, gap = int(count), int(gap)
    except (TypeError, ValueError):
        raise ValueError("Enter the day, how many matches, minutes between matches and the time the day ends")
    if not (1 <= count <= 50 and 1 <= gap <= 600):
        raise ValueError("How many matches must be 1-50 and minutes between matches 1-600")
    sched = T["schedule"]
    today = [v["when"] for v in sched.values() if v.get("when", "").startswith(date)]
    if not today:
        raise ValueError("That day has no scheduled matches yet")
    step = datetime.timedelta(minutes=gap)
    cursor = datetime.datetime.strptime(max(today), FORMAT) + step
    played = {m["id"] for m in T["matches"] if m["sa"] is not None}
    later = sorted((v["when"], k) for k, v in sched.items() if k not in DEPENDS and k not in played and v.get("when") and v["when"][:10] > date)
    moved = []
    for when, k in later[:count]:
        if cursor + step > end:
            break
        moved.append((when, k))
        sched[k] = {"when": cursor.strftime(FORMAT), "court": sched[k].get("court", "")}
        cursor += step
    if not moved:
        raise ValueError(f"No time left on that day: the last match is at {max(today)[11:]} and the day ends at {until}")
    if close_gap:
        keys = {k for _, k in moved}
        for day in {w[:10] for w, _ in moved}:
            gone = [w for w, k in moved if w[:10] == day]
            rest = [(v["when"], k) for k, v in sched.items() if k not in DEPENDS and k not in keys and v.get("when", "").startswith(day)]
            if rest and min(r[0] for r in rest) > max(gone):  # only when the moved matches were the first ones of that day
                delta = datetime.datetime.strptime(min(r[0] for r in rest), FORMAT) - datetime.datetime.strptime(min(gone), FORMAT)
                for _, k in rest:
                    sched[k]["when"] = (datetime.datetime.strptime(sched[k]["when"], FORMAT) - delta).strftime(FORMAT)
    return len(moved), moved[0][1], cursor


def postpone_day(T, date, to=None, gap=None):
    """Rain-out or no-show: every league match on `date` that was not played moves to the next day (or `to`), ahead of that day's own
    unplayed matches, which slide later by the time the moved ones take. Played matches and knockouts never move.
    gap = minutes per match (default: the spacing of that day's matches, else 24)."""
    D = lambda d: datetime.datetime.strptime(d, "%Y-%m-%d")
    try:
        day = D(date)
        to = to or (day + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        D(to)
    except (TypeError, ValueError):
        raise ValueError("Pick a valid day")
    if to == date:
        raise ValueError("Pick a different day to move them to")
    sched, played = T["schedule"], {m["id"] for m in T["matches"] if m["sa"] is not None}
    league = lambda d: sorted((v["when"], k) for k, v in sched.items() if k not in DEPENDS and v.get("when", "").startswith(d))
    moved, there = [(w, k) for w, k in league(date) if k not in played], league(to)
    if not moved:
        raise ValueError("Nothing to push: every match on that day is played or none is scheduled")
    if any(k in DEPENDS and v.get("when", "").startswith(to) for k, v in sched.items()):
        raise ValueError("That day has knockout matches. Pick another day")
    if gap in (None, ""):
        times = [datetime.datetime.strptime(w, FORMAT) for w, _ in league(date)]
        gap = min((b - a for a, b in zip(times, times[1:])), default=datetime.timedelta(minutes=24)) // datetime.timedelta(minutes=1)
    try:
        step = datetime.timedelta(minutes=int(gap))
    except (TypeError, ValueError):
        raise ValueError("Minutes per match must be a whole number")
    if not 1 <= step.total_seconds() / 60 <= 600:
        raise ValueError("Minutes per match must be 1-600")
    free = [(w, k) for w, k in there if k not in played]
    if free:
        start = datetime.datetime.strptime(free[0][0], FORMAT)
        for w, k in free:  # the day's own unplayed matches slide later
            sched[k]["when"] = (datetime.datetime.strptime(w, FORMAT) + step * len(moved)).strftime(FORMAT)
    elif there:
        start = datetime.datetime.strptime(there[-1][0], FORMAT) + step
    else:
        start = datetime.datetime.strptime(to + moved[0][0][10:], FORMAT)
    for i, (_, k) in enumerate(moved):
        sched[k]["when"] = (start + step * i).strftime(FORMAT)
    return len(moved), to


def _live_target(T, ids, key):
    """Sets needed to win this match; refuses a match that is not ready or already has a result."""
    if key in DEPENDS:
        node = next((n for n in playoffs(T, ids) if n["key"] == key), None)
        if not node or not (node["a"] and node["b"]) or node["provisional"]:
            raise ValueError("The teams for this match are not decided yet")
        done, n = node["sa"] is not None, T["settings"]["koSets"][key]
    else:
        m = next((x for x in T["matches"] if x["id"] == key), None)
        if not m:
            raise ValueError("No such match")
        done, n = m["sa"] is not None, T["settings"]["setsToWin"]
    if done:
        raise ValueError("This match already has a result. Clear it first to score it live")
    if T["live"].get(key, {}).get("paused"):
        raise ValueError("The match is paused. Resume it first")
    return n


def live_pause(T, key, on=True):
    """Pause (break, rain, injury) or resume a match that is being scored live. Points and sets are frozen while paused."""
    L = T["live"].get(key)
    if not L:
        raise ValueError("Start live scoring first")
    L["paused"] = bool(on)


def live_point(T, ids, key, side, delta=1):
    """+1 / -1 point for side 'a' or 'b' in the set being played; the first call puts the match live (delta 0 just starts it)."""
    _live_target(T, ids, key)
    try:
        delta = int(delta)
    except (TypeError, ValueError):
        raise ValueError("Bad point")
    if side not in ("a", "b") or delta not in (-1, 0, 1):
        raise ValueError("Bad point")
    cur = T["live"].setdefault(key, {"sets": [], "cur": [0, 0]})["cur"]
    i = 0 if side == "a" else 1
    cur[i] = max(0, cur[i] + delta)


def live_end_set(T, ids, key):
    """Close the current set (higher score wins it). When a team has won enough sets the result is saved by itself. True if the match ended."""
    n = _live_target(T, ids, key)
    L = T["live"].get(key)
    if not L:
        raise ValueError("Start live scoring first")
    a, b = L["cur"]
    if a == b:
        raise ValueError("A set cannot end level")
    L["sets"].append([a, b])
    L["cur"] = [0, 0]
    wa = sum(x > y for x, y in L["sets"])
    wb = len(L["sets"]) - wa
    if max(wa, wb) < n:
        return False
    sets = L["sets"]
    set_result(T, ids, key, wa, wb)  # also drops the live entry
    T["sets"][key] = sets
    return True


def live_set(T, ids, key, a, b):
    """Type the points of the set in progress directly (instead of +1 clicks)."""
    _live_target(T, ids, key)
    try:
        a, b = int(a), int(b)
    except (TypeError, ValueError):
        raise ValueError("Points must be whole numbers")
    if not (0 <= a <= 99 and 0 <= b <= 99):
        raise ValueError("Points must be between 0 and 99")
    T["live"].setdefault(key, {"sets": [], "cur": [0, 0]})["cur"] = [a, b]


def set_scores(T, ids, key, sets):
    """A match already played (or never scored live): type the points of every set. Sets won are worked out, the result is saved
    (replacing any earlier one) and the set scores are kept on the match."""
    n = T["settings"]["koSets"][key] if key in DEPENDS else T["settings"]["setsToWin"]
    try:
        sets = [[int(x), int(y)] for x, y in sets]
    except (TypeError, ValueError):
        raise ValueError("Set scores must be whole numbers")
    if not sets or any(not (0 <= x <= 99 and 0 <= y <= 99) or x == y for x, y in sets):
        raise ValueError("Every set needs two different scores between 0 and 99")
    wa = wb = 0
    for x, y in sets:
        if n in (wa, wb):
            raise ValueError("The match was already decided before the last set")
        wa, wb = wa + (x > y), wb + (y > x)
    if max(wa, wb) != n:
        raise ValueError(f"The match is not finished: a team needs {n} sets to win")
    set_result(T, ids, key, wa, wb)
    T["sets"][key] = sets


def live_undo_set(T, key):
    """Take the last finished set back into the set in progress (a set closed by mistake)."""
    L = T["live"].get(key)
    if L and L.get("paused"):
        raise ValueError("The match is paused. Resume it first")
    if not L or not L["sets"]:
        raise ValueError("No finished set to take back")
    L["cur"] = L["sets"].pop()


def move_first(T, date, count, to, gap=None):
    """Move the first `count` league matches of `date` (played or not) to the day `to`, keeping their order and spacing. They go in front of
    any matches that day already has (which slide later). The matches left on `date` move up so that day starts at its usual time again.
    This also undoes a push to the next day. Knockouts never move."""
    D = lambda d: datetime.datetime.strptime(d, "%Y-%m-%d")
    try:
        D(date)
        D(to)
        count = int(count)
    except (TypeError, ValueError):
        raise ValueError("Pick a valid day and a whole number of matches")
    if to == date:
        raise ValueError("Pick a different day to move them to")
    sched = T["schedule"]
    league = lambda d: sorted((v["when"], k) for k, v in sched.items() if k not in DEPENDS and v.get("when", "").startswith(d))
    here, there = league(date), league(to)
    if not 1 <= count <= len(here):
        raise ValueError(f"That day has {len(here)} scheduled matches. Choose 1 to {len(here)}")
    if any(k in DEPENDS and v.get("when", "").startswith(to) for k, v in sched.items()):
        raise ValueError("That day has knockout matches. Pick another day")
    parse = lambda w: datetime.datetime.strptime(w, FORMAT)
    if gap in (None, ""):
        times = [parse(w) for w, _ in here]
        gap = min((b - a for a, b in zip(times, times[1:])), default=datetime.timedelta(minutes=24)) // datetime.timedelta(minutes=1)
    try:
        step = datetime.timedelta(minutes=int(gap))
    except (TypeError, ValueError):
        raise ValueError("Minutes per match must be a whole number")
    moved, rest = here[:count], here[count:]
    first = parse(moved[0][0])
    start = parse(there[0][0]) if there else D(to).replace(hour=first.hour, minute=first.minute)
    for w, k in there:  # the target day's own matches slide later
        sched[k]["when"] = (parse(w) + step * count).strftime(FORMAT)
    for w, k in rest:  # the source day starts again at its usual time
        sched[k]["when"] = (parse(w) - (parse(rest[0][0]) - first)).strftime(FORMAT)
    offsets = [parse(w) - first for w, _ in moved]
    for off, (_, k) in zip(offsets, moved):
        sched[k]["when"] = (start + off).strftime(FORMAT)
    return count


def set_potm(T, key, name):
    """Player of the match: free text written by the admin (blank clears it). key is a league match id or a playoff key."""
    if key not in DEPENDS and not any(m["id"] == key for m in T["matches"]):
        raise ValueError("No such match")
    name = " ".join(str(name or "").split())
    if len(name) > 60:
        raise ValueError("Keep the name under 60 characters")
    if name:
        T["potm"][key] = name
    else:
        T["potm"].pop(key, None)


def update_settings(T, **kw):
    f = kw.get("format")
    if f not in (None, ""):
        if f not in FORMATS:
            raise ValueError("Unknown playoff format")
        if f != T["settings"].get("format"):  # different knockout matches: earlier playoff results, dates and awards no longer apply
            T["settings"]["format"] = f
            T["playoffs"].clear()
            gone = set(DEPENDS) - set(FORMATS[f][0])
            for d in (T["schedule"], T["potm"]):
                for k in gone:
                    d.pop(k, None)
    try:
        for k in DEFAULTS:
            if k not in ("koSets", "format") and kw.get(k) not in (None, ""):
                T["settings"][k] = int(kw[k])
        for k, v in (kw.get("koSets") or {}).items():
            if k in DEFAULTS["koSets"] and v not in (None, ""):
                T["settings"]["koSets"][k] = int(v)
    except (TypeError, ValueError):
        raise ValueError("Settings must be whole numbers")
    if T["settings"]["setsToWin"] < 1 or any(v < 1 for v in T["settings"]["koSets"].values()):
        raise ValueError("Sets to win must be at least 1")


def view(T, ids):
    po = playoffs(T, ids, live=True)
    final = po[-1]
    f = fmt(T, len(ids))
    return {"endedAt": T.get("endedAt"), "settings": T["settings"], "format": f, "qualify": FORMATS[f][1], "keys": FORMATS[f][0], "matches": numbered(T), "standings": standings(T, ids), "playoffs": po,
            "schedule": T.get("schedule", {}), "live": T.get("live", {}), "sets": T.get("sets", {}), "potm": T.get("potm", {}), "leagueDone": league_done(T), "champion": final["winner"], "rounds": max((m["round"] for m in T["matches"]), default=0)}
