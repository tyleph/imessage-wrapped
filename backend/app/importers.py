from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cached_property
from zoneinfo import ZoneInfo
from datetime import datetime
from statistics import median
from html import escape
from pathlib import Path
from calendar import month_abbr, day_abbr
import os, re, sqlite3, sys
from check_messages import DB, EPOCH, KINDS, body_text, scan


def readonly(path):
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    db.execute("pragma query_only=on")
    db.execute("begin")
    return db


def normalize(s):
    s = (s or "").strip().casefold()
    if "@" in s or re.search("[a-z]", s):
        return s
    digits = re.sub(r"\D", "", s)
    if len(digits) == 10 and not s.startswith("+"):
        digits = "1" + digits
    return digits


def contacts():
    cards = defaultdict(set)
    root = Path.home() / "Library/Application Support/AddressBook"
    for source, path in enumerate(sorted(root.rglob("AddressBook-v*.abcddb"))):
        db = readonly(path)
        for table, col in [
            ("phonenumber", "zfullnumber"),
            ("emailaddress", "zaddress"),
        ]:
            for pk, first, last, nick, org, addr in db.execute(f"""
                select r.z_pk,zfirstname,zlastname,znickname,zorganization,a.{col}
                from zabcd{table} a join zabcdrecord r on a.zowner=r.z_pk"""):
                name = " ".join(filter(None, [first, last])).strip() or nick or org
                if name and normalize(addr):
                    cards[normalize(addr)].add((f"card{source}.{pk}", name))
        db.close()
    return {k: next(iter(v)) for k, v in cards.items() if len(v) == 1}


with open("/etc/localtime", "rb") as local_zone:
    LOCAL = ZoneInfo.from_file(local_zone)


@dataclass
class Msg:
    t: float
    who: str
    text: str
    guid: str

    @cached_property
    def dt(self):
        return datetime.fromtimestamp(self.t, LOCAL)


ME = "me"


def load(year):
    cards = contacts()
    db = readonly(DB)
    labels = {ME: "You"}
    people = {}
    for i, addr in db.execute("select rowid,id from handle order by rowid"):
        key = normalize(addr)
        person, name = cards.get(key, ("raw" + (key or str(i)), None))
        people[i] = person
        labels.setdefault(person, name or f"Guest {i}")
    dm = dict(db.execute("select chat_id,handle_id from chat_handle_join"))
    names = dict(db.execute("select rowid,display_name from chat"))
    bounds = [
        (int(datetime(y, 1, 1).timestamp()) - EPOCH) * 10**9 for y in (year, year + 1)
    ]
    direct, groups, rx = (defaultdict(list) for _ in range(3))
    allmsgs, seen = [], set()
    for row in db.execute(
        """
        select m.rowid,m.guid,m.date,m.is_from_me,m.handle_id,m.text,m.attributedBody,
        coalesce(m.associated_message_type,0),m.associated_message_guid,m.item_type,c.rowid,c.style
        from message m left join chat_message_join j on j.message_id=m.rowid
        left join chat c on j.chat_id=c.rowid
        where m.service='iMessage' and m.date>=? and m.date<?
        order by m.date,m.rowid,c.rowid""",
        bounds,
    ):
        mid, guid, date, mine, h, plain, blob, code, target, item, cid, style = row
        if mid in seen:
            continue
        seen.add(mid)
        if code == 1000 or 2000 <= code <= 2007:
            if target:
                rx[target.split("/")[-1].removeprefix("bp:")].append(
                    "sticker" if code == 1000 else KINDS[code % 1000]
                )
            continue
        if item or code not in (0, 2, 3):
            continue
        who = ME if mine else people.get(h, "unknown")
        labels["unknown"] = "Unknown sender"
        m = Msg(
            date / 1e9 + EPOCH,
            who,
            (plain or body_text(blob) or "").replace("\ufffc", "").strip(),
            guid,
        )
        allmsgs.append(m)
        if style == 45 and dm.get(cid) in people:
            direct[people[dm[cid]]].append(m)
        elif style == 43:
            groups[cid].append(m)
    c, _, _ = scan(db, year)
    assert c["sent"] == sum(m.who == ME for m in allmsgs)
    assert len(allmsgs) == c["sent"] + c["received"]
    db.close()
    return labels, names, allmsgs, direct, groups, rx
