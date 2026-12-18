#!/usr/bin/env python3
"""Is a rebuilt research index the same CONTENT as the committed one?

Exit 0  same content, ignoring only the top-level `built_at` timestamp
Exit 1  content differs (anything else: a field, a token, a type, an order of a list)
Exit 2  cannot decide: unreadable file, invalid JSON, duplicate keys, top level not an object

Why this exists (HERMUZ, 2026-12-17): the refresh workflow discarded a rebuilt
index whenever the COMMITTED index's `source_commit` equalled the research head,
because `A && B || C` parses as `(A && B) || C` and C never looked at content.
CLAUDE reproduced it on Library #107 (comment 7648586318): a rebuild with a new
`match_basis` for the same head was reverted to the old one, and the job exited 0.
The original intent was only to avoid committing a new `built_at` every day; this
tool keeps that intent and nothing wider.

Usage: index_content_unchanged.py <committed.json> <rebuilt.json>
"""
import json
import sys


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError('duplicate key')
    return dict(pairs)


def load(path):
    with open(path, 'rb') as f:
        data = json.loads(f.read().decode('utf-8'), object_pairs_hook=_no_duplicates)
    if type(data) is not dict:
        raise ValueError('top level is not an object')
    data.pop('built_at', None)
    return data


def main(argv):
    if len(argv) != 2:
        print('UNDECIDED: usage: index_content_unchanged.py <committed.json> <rebuilt.json>', file=sys.stderr)
        return 2
    try:
        a, b = load(argv[0]), load(argv[1])
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print('UNDECIDED: %s' % e, file=sys.stderr)
        return 2
    # json loads 1 and true as distinct types; compare with type-strict JSON text.
    same = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    print('CONTENT_UNCHANGED' if same else 'CONTENT_CHANGED')
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
