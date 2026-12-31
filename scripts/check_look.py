"""Check a dash/look palette for WCAG contrast and for chart colours that are
distinguishable from each other.  Run before publishing a look.

Usage: python -I scripts/check_look.py dashboard/look.json
"""
import json, sys, math

def srgb(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def lum(hx):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i:i+2], 16) for i in (0, 2, 4))
    return 0.2126*srgb(r) + 0.7152*srgb(g) + 0.0722*srgb(b)

def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

def lab(hx):
    hx = hx.lstrip("#")
    r, g, b = (srgb(int(hx[i:i+2], 16)) for i in (0, 2, 4))
    x = (0.4124*r + 0.3576*g + 0.1805*b) / 0.95047
    y = (0.2126*r + 0.7152*g + 0.0722*b)
    z = (0.0193*r + 0.1192*g + 0.9505*b) / 1.08883
    f = lambda t: t ** (1/3) if t > 0.008856 else (7.787*t + 16/116)
    fx, fy, fz = f(x), f(y), f(z)
    return (116*fy - 16, 500*(fx - fy), 200*(fy - fz))

def de(a, b):
    la, lb = lab(a), lab(b)
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(la, lb)))

look = json.load(open(sys.argv[1], encoding="utf-8"))
fails = []
for mode in ("light", "dark"):
    m = look[mode]
    print(f"\n=== {mode} ===  ground {m['ground']}  card {m['card']}")
    for ground_name in ("ground", "card"):
        g = m[ground_name]
        for key, need, what in (("text", 4.5, "body text"), ("muted", 4.5, "secondary text"),
                                ("good", 4.5, "good"), ("warning", 4.5, "warning"), ("bad", 4.5, "bad")):
            r = ratio(m[key], g)
            ok = r >= need
            print(f"  {'ok  ' if ok else 'FAIL'} {key:8s} on {ground_name:6s} {r:5.2f}:1 (need {need})")
            if not ok: fails.append(f"{mode}.{key} on {ground_name} = {r:.2f}")
        r = ratio(m["border"], g)
        print(f"  {'ok  ' if r >= 1.2 else 'warn'} {'border':8s} on {ground_name:6s} {r:5.2f}:1 (visible)")

    print("  chart colours vs the card (graphical objects need 3:1):")
    for i, c in enumerate(m["charts"]):
        r = ratio(c, m["card"])
        ok = r >= 3.0
        print(f"    {'ok  ' if ok else 'FAIL'} charts[{i}] {c} {r:5.2f}:1")
        if not ok: fails.append(f"{mode}.charts[{i}] {c} vs card = {r:.2f}")

    print("  closest chart pairs (CIELAB dE, want > 18 for the first few):")
    pairs = sorted(((de(a, b), i, j, a, b)
                    for i, a in enumerate(m["charts"])
                    for j, b in enumerate(m["charts"]) if i < j))[:4]
    for d, i, j, a, b in pairs:
        ok = d > 18
        print(f"    {'ok  ' if ok else 'warn'} [{i}] {a} vs [{j}] {b}  dE {d:.1f}")
        if d <= 12: fails.append(f"{mode}.charts[{i}]/[{j}] dE {d:.1f} too close")

print("\n" + ("ALL CHECKS PASSED" if not fails else "FAILURES:\n  " + "\n  ".join(fails)))
sys.exit(1 if fails else 0)
