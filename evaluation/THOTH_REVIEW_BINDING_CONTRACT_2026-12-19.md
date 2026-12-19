# Review binding contract

BOUND_REVIEW_SOURCE means only that card identity and the two byte digests match the supplied record. It does not authenticate the record, validate the review's semantic verdict, establish reviewer identity or independence, or authorize promotion.

Consumers must display the original review source and original card limits. Never derive ACCEPT, independent validation, or canonical promotion from a binding status. Sidecar verdict and independence fields are assertions, not verified outputs.

SEMER counterexample: review bytes REJECT, record verdict ACCEPT and independent=true, matching hashes. Binding succeeds; semantic acceptance must not follow.

Source: https://github.com/Sangaa/ARGO-Library/pull/215#issuecomment-7861090867

The search integration must preserve this boundary. No full corpus execution or independent validation is claimed here.
