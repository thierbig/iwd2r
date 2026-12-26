"""0x4AED10 CGameEffectInvisible::ApplyEffect(this, CGameSprite*).

Flags 0 and 2 plain, 1 improved invisibility: text, visual effect, icon and state;
a permanent one is in the header.  Improved invisibility without an enemy nearby
clears the first-strike flag.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4AED10, 'CGameEffectInvisible')
build = t.builder(CASE)

SETS = {
    f'{n}-enemy{e}': {**s, 'spr': {**s['spr'], ('base', 0x2FC, 1): 0x7F}, 'ret': {'IsEnemyNearby': e}}
    for e in (0, 1) for n, s in t.grid(flags=(0, 1, 2, 3), amounts=(5,)).items()
}
