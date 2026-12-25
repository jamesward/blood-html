#!/usr/bin/env python3
"""Writes entities.blood from the WHATWG list of named character references.

Usage: python3 tools/entities.py [entities.json]   (default: fetches it)
"""
import json, sys, urllib.request

URL = "https://html.spec.whatwg.org/entities.json"
data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else json.load(urllib.request.urlopen(URL))
semi = sorted((k[1:-1], v["characters"]) for k, v in data.items() if k.endswith(";"))
legacy = sorted({k[1:] for k in data if not k.endswith(";")})

def lit(s):
    out = ""
    for ch in s:
        o = ord(ch)
        if ch == '"': out += '\\"'
        elif ch == "\\": out += "\\\\"
        elif ch == "$": out += "$$"
        elif 0x20 <= o < 0x7F: out += ch
        else: out += "\\u{%x}" % o
    return '"' + out + '"'

def rows(xs):
    return ",\n    ".join(xs)

src = f'''/// The HTML named character references, generated from the WHATWG list
/// (https://html.spec.whatwg.org/entities.json) by `tools/entities.py`. Don't edit by hand.
namespace whatwg

/// Every name that takes a `;`, sorted by byte, without its `&` and `;`.
pub const whatwg.ENTITY_NAMES: [str; {len(semi)}] = [
    {rows(lit(n) for n, _ in semi)},
]

/// What each of `ENTITY_NAMES` stands for.
pub const whatwg.ENTITY_VALUES: [str; {len(semi)}] = [
    {rows(lit(v) for _, v in semi)},
]

/// The names a document may also write without the `;` (`&amp`, `&copy`), sorted.
pub const whatwg.LEGACY_ENTITY_NAMES: [str; {len(legacy)}] = [
    {rows(lit(n) for n in legacy)},
]
'''
open("entities.blood", "w").write(src)
print(f"{len(semi)} names, {len(legacy)} legacy")
