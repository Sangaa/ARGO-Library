"""Control: replace declared_class's first-non-empty loop with first-KNOWN-class (prefix match for qualified labels).
If the card's mechanism is right, the four MISS rows of probe_669 must turn ok on this copy. Run: python3 -I -B make_control.py <tools dir>"""
import pathlib, sys
p = pathlib.Path(sys.argv[1]) / 'self_observation.py'; s = p.read_text()
old = """        if isinstance(value, str) and value.strip():
            return value.strip().upper()"""
new = """        if isinstance(value, str) and value.strip():
            v = value.strip().upper()
            for known in sorted(ORDER, key=len, reverse=True):
                if v == known or v.startswith(known + ' ') or v.startswith(known + ',') or v.startswith(known + '('):
                    return known"""
assert s.count(old) == 1; p.write_text(s.replace(old, new)); print('CONTROL_APPLIED')
