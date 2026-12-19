from review_binding import git_blob, review_status
import re

def check_sidecar(card_id, card_bytes, review_bytes, record):
    if record is None:
        return 'NO_REVIEW'
    if not isinstance(record, dict):
        return 'INVALID_REVIEW'
    state = review_status(card_id, card_bytes, {'card_id':record.get('card_id'),'blob':record.get('card_blob')})
    if state != 'BOUND_REVIEW':
        return state
    digest = record.get('review_blob')
    if not isinstance(digest,str) or not re.fullmatch(r'[0-9a-f]{40}',digest):
        return 'INVALID_REVIEW'
    if not isinstance(review_bytes, bytes):
        return 'MISSING_REVIEW_SOURCE'
    if git_blob(review_bytes) != digest:
        return 'STALE_REVIEW_SOURCE'
    return 'BOUND_REVIEW_SOURCE'
