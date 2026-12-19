"""Optional retrieval display; byte binding is not review validation."""
import json
from pathlib import Path
from review_sidecar import check_sidecar


def evidence(root, cid):
    root = Path(root)
    card = (root / 'cards' / (cid + '.json')).read_bytes()
    lines = ['limits: ' + json.loads(card)['limits']]
    directory = (root / 'evaluation').resolve()
    for p in sorted(directory.glob('*REVIEW_LINK*.json')):
        try:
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
