"""0x4B2990 CGameEffectForceVisible::ApplyEffect(this, CGameSprite*).

Improved invisibility only loses its first strike flag; the rest becomes visible.  Invisibility 0 and 2 go from both lists.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B2990, 'CGameEffectForceVisible')
build = t.builder(CASE)

SETS = {
    f'{n}-base{b:x}-now{d:x}': {**s, 'spr': {**s['spr'], ('base', 0x18, 4): b, ('derived', 0, 4): d}}
    for b in (0, 0x10, 0x400000, 0xFFFFFFFF) for d in (0, 0x10, 0x400000, 0xFFFFFFFF)
    for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)).items()
}
