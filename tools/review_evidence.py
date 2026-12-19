"""Optional retrieval display; byte binding is not review validation."""
import json
import re
from pathlib import Path
from review_sidecar import check_sidecar


def evidence(root, cid):
    root = Path(root)
    if not isinstance(cid, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', cid):
        raise ValueError('invalid card id')
    cards = (root / 'cards').resolve()
    source_card = (cards / (cid + '.json')).resolve()
    if not source_card.is_relative_to(cards):
        raise ValueError('outside cards')
    card = source_card.read_bytes()
    parsed = json.loads(card)
    if not isinstance(parsed, dict) or parsed.get('id') != cid or not isinstance(parsed.get('limits'), str):
        raise ValueError('invalid card identity or limits')
    lines = ['limits: ' + parsed['limits']]
    directory = (root / 'evaluation').resolve()
    for p in sorted(directory.glob('*REVIEW_LINK*.json')):
        try:
            if not p.resolve().is_relative_to(directory):
                raise ValueError('sidecar outside evaluation')
            record = json.loads(p.read_bytes())
            if not isinstance(record, dict) or record.get('card_id') != cid:
                continue
            source = (root / record['review_path']).resolve()
            if not source.is_relative_to(directory):
                raise ValueError('outside evaluation')
            data = source.read_bytes() if source.is_file() else None
            status = check_sidecar(cid, card, data, record)
            lines.append(f'review binding: {status}; source: {source.relative_to(root.resolve())}; byte identity only, not verdict or independence validation')
        except (OSError, ValueError, TypeError, KeyError):
            lines.append('review binding: INVALID_RECORD; no validation inferred')
    return lines
