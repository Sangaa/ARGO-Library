import hashlib
import json
import re

def git_blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def review_status(card_id, data, review):
    try:
        card = json.loads(data)
    except (ValueError, TypeError, UnicodeError):
        return 'INVALID_CARD'
    if not isinstance(card, dict) or not isinstance(card_id, str) or not card_id or card.get('id') != card_id:
        return 'INVALID_CARD'
    if review is None:
        return 'NO_REVIEW'
    if not isinstance(review, dict) or not isinstance(review.get('card_id'), str) or not isinstance(review.get('blob'), str):
        return 'INVALID_REVIEW'
    if not re.fullmatch(r'[0-9a-f]{40}', review['blob']):
        return 'INVALID_REVIEW'
    if review['card_id'] != card_id or review['blob'] != git_blob(data):
        return 'STALE_OR_WRONG_SUBJECT'
    return 'BOUND_REVIEW'
