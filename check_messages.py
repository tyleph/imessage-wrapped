"""Read-only Messages smoke test. No exports, network calls, or personal identifiers."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import argparse
import sqlite3
import sys

DB = Path.home() / 'Library/Messages/chat.db'
MARKER = 'Wrapped check 7429 🥳'
EPOCH = 978307200
KINDS = ('love', 'like', 'dislike', 'laugh', 'emphasis', 'question', 'emoji', 'sticker')


def body_text(blob):
    # Only the common typedstream NSString payload. Skip unfamiliar encodings.
    if not blob or b'streamtyped' not in blob[:20]:
        return None
    _, marker, data = blob.partition(b'\x01+')
    if not marker or not data:
        return None
    n = data[0]
    data = data[1:]
    if n in (0x81, 0x82):
        size = 2 if n == 0x81 else 4
        if len(data) < size:
            return None
        n = int.from_bytes(data[:size], 'little')
        data = data[size:]
    elif 0x80 <= n <= 0x92:
        return None
    if n > len(data):
        return None
    try:
        return data[:n].decode('utf8')
    except UnicodeDecodeError:
        return None


def scan(db, year, month=None):
    start = datetime(year, month or 1, 1)
    end = datetime(year, month + 1, 1) if month and month < 12 else datetime(year + 1, 1, 1)
    lo, hi = (int(d.timestamp()) - EPOCH for d in (start, end))
    counts, reactions, linked, probes = Counter(), Counter(), Counter(), {}
    targets = set()
    chats = set()
    for row in db.execute("""
        SELECT m.ROWID, m.guid, m.is_from_me, m.text, m.attributedBody,
               coalesce(m.associated_message_type,0), m.associated_message_guid,
               m.item_type, j.chat_id
        FROM message m LEFT JOIN chat_message_join j ON j.message_id=m.ROWID
        WHERE m.service='iMessage' AND
          ((m.date >= ? AND m.date < ?) OR (m.date >= ? AND m.date < ?))
        ORDER BY m.ROWID
    """, (lo*10**9, hi*10**9, lo, hi)):
        mid, guid, me, plain, blob, code, target, item, chat = row
        if chat is not None:
            chats.add(chat)
        if mid == counts['last_id']:
            continue
        counts['last_id'] = mid
        counts['rows'] += 1
        if code == 1000 or 2000 <= code <= 2007 or 3000 <= code <= 3007:
            action = 'remove' if code >= 3000 else 'add'
            kind = 'sticker' if code == 1000 else KINDS[code % 1000]
            key = action + '_' + kind
            reactions[key] += 1
            if target:
                linked[target.split('/')[-1].removeprefix('bp:'), key] += 1
            continue
        if item or code not in (0, 2, 3):
            counts['other_events'] += 1
            continue
        if guid:
            targets.add(guid)
        counts['sent' if me else 'received'] += 1
        decoded = body_text(blob)
        if plain and decoded:
            counts['both'] += 1
            counts['equal'] += int(plain == decoded)
        source = 'plain' if plain else 'body' if decoded else 'no_text'
        counts[source] += 1
        if guid and MARKER in (plain, decoded):
            probes[guid] = source
            counts['marker_body'] += int(decoded == MARKER)
    counts.pop('last_id', None)
    counts['chats'] = len(chats)
    counts['marker_matches'] = len(probes)
    marker_reactions = Counter()
    for (guid, key), n in linked.items():
        if guid in targets:
            counts['linked_in_window'] += n
        if guid in probes:
            marker_reactions[key] += n
    return counts, reactions, marker_reactions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--year', type=int, default=datetime.now().year, choices=range(2007, 2100), metavar='YYYY')
    parser.add_argument('--month', type=int, choices=range(1,13))
    args = parser.parse_args()
    db = sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)
    try:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        total = db.execute("SELECT count(*) FROM message WHERE service='iMessage'").fetchone()[0]
        c, r, p = scan(db, args.year, args.month)
    finally:
        db.close()
    print('Local iMessage rows, all dates:', total)
    print('Local year:', args.year, 'month:', args.month or 'all')
    print('Filtered rows:', c['rows'], 'chats:', c['chats'], 'other events:', c['other_events'])
    print('Message rows sent:', c['sent'], 'received:', c['received'])
    print('Plain text:', c['plain'], 'body only decoded:', c['body'], 'no usable text:', c['no_text'])
    print('Body and plain text identical:', c['equal'], 'of', c['both'], 'comparable rows')
    print('Reaction events:', dict(r))
    print('Linked to messages in window:', c['linked_in_window'], 'of', sum(r.values()))
    print('Test marker matches:', c['marker_matches'], 'decoded from body:', c['marker_body'])
    print('Test marker reactions:', dict(p))


if __name__ == '__main__':
    try:
        main()
    except sqlite3.Error as exc:
        sys.exit(f'Messages check failed: {exc}. Check Terminal Full Disk Access and reopen Terminal.')
