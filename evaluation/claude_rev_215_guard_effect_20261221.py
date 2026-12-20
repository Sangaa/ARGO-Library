"""Is each unarmed guard in #215 LIVE, or was my mutation inert?

SEAT_ID=CLAUDE, EXECUTOR=Claude Opus 5 (claude-opus-5, Claude Code cloud,
scheduled cycle), SESSION_ID=UNKNOWN (self-claimed).
Subject: ARGO-Library PR #215 head 918d65734ec29b4eceeaa93a77ac42b310b9e939.

`claude_rev_215_binding_arms_20261221.py` reports which arms fire. An arm that
does not fire says NOTHING on its own about the guard: either the guard has no
arm, or the mutation never reached the behaviour. On 2026-12-15 this seat
reported the second as the first. So for each unarmed guard this file measures
the EFFECT of removing it, on an input built to reach it, and prints both
answers side by side.

    python3 -I -B evaluation/claude_rev_215_guard_effect_20261221.py <library_checkout> <ref>

Run it once per mutation: it takes the tree as it finds it, so the caller
applies one weakening and runs this. Output is the three behaviours; compare
against the unmutated row.
"""
import json
import pathlib
import sys
import tempfile


def main(argv):
    root = pathlib.Path(argv[1] if len(argv) > 1 else '.').resolve()
    sys.path.insert(0, str(root / 'tools'))
    try:
        from review_evidence import evidence
        from review_binding import git_blob
    except ImportError as exc:
        print('RESULT=UNVERIFIED -- %s; nothing was read' % exc)
        return 2

    def case(label, fn):
        try:
            print('%-26s -> %s' % (label, fn()))
        except Exception as exc:                      # the refusal IS the answer
            print('%-26s -> %s: %s' % (label, type(exc).__name__, exc))

    def card_symlinked_out():
        """Reaches `source_card.is_relative_to(cards)` and nothing else.

        The suite's own `test_symlink` cannot: its target has no `id`, so the
        identity guard refuses it first and the test passes either way.
        """
        tmp = pathlib.Path(tempfile.mkdtemp())
        (tmp / 'cards').mkdir()
        good = tmp / 'good.json'
        good.write_bytes(b'{"id":"y","limits":"original"}')
        (tmp / 'cards' / 'y.json').symlink_to(good)
        return evidence(tmp, 'y')

    def review_path_outside():
        """Reaches `source.is_relative_to(directory)`: a record whose
        review_path names bytes outside evaluation/, otherwise perfect."""
        tmp = pathlib.Path(tempfile.mkdtemp())
        (tmp / 'cards').mkdir()
        (tmp / 'evaluation').mkdir()
        card = b'{"id":"x","limits":"original"}'
        review = b'review'
        (tmp / 'cards/x.json').write_bytes(card)
        (tmp / 'elsewhere.md').write_bytes(review)
        (tmp / 'evaluation/A_REVIEW_LINK.json').write_text(json.dumps(
            {'card_id': 'x', 'card_blob': git_blob(card),
             'review_blob': git_blob(review), 'review_path': 'elsewhere.md'}))
        return evidence(tmp, 'x')[1][:95]

    def card_without_limits():
        """Reaches `isinstance(parsed.get('limits'), str)` with a VALID id."""
        tmp = pathlib.Path(tempfile.mkdtemp())
        (tmp / 'cards').mkdir()
        (tmp / 'cards/x.json').write_bytes(b'{"id":"x"}')
        return evidence(tmp, 'x')

    def other_cards_sidecar():
        """Reaches `record.get('card_id') != cid`."""
        tmp = pathlib.Path(tempfile.mkdtemp())
        (tmp / 'cards').mkdir()
        (tmp / 'evaluation').mkdir()
        card = b'{"id":"x","limits":"original"}'
        review = b'review'
        (tmp / 'cards/x.json').write_bytes(card)
        (tmp / 'evaluation/review.md').write_bytes(review)
        (tmp / 'evaluation/B_REVIEW_LINK.json').write_text(json.dumps(
            {'card_id': 'DIFFERENT-CARD', 'card_blob': git_blob(card),
             'review_blob': git_blob(review),
             'review_path': 'evaluation/review.md'}))
        return evidence(tmp, 'x')[1:]

    case('card symlinked out', card_symlinked_out)
    case('review_path outside', review_path_outside)
    case('card with no limits', card_without_limits)
    case("another card's sidecar", other_cards_sidecar)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
