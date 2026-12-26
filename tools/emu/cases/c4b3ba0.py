"""0x4B3BA0 CGameEffectAlignmentChange::ApplyEffect(this, CGameSprite*).

The object types get the alignment in the flags; a permanent effect stores the
start type too, built from the live one (0x4B3C2A).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B3BA0, 'CGameEffectAlignmentChange')
build = t.builder(CASE)

SETS = {
    f'{n}-align{a:x}': {**s, 'sraw': {0x20 + 0x15: (1, a), 0x3DFA + 0x15: (1, b), 0x3E36 + 0x15: (1, 0x11)}}
    for a, b in ((0x11, 0x33), (0x22, 0x12))
    for n, s in t.grid(flags=(0, 0x32), amounts=(5,), secondary=(1,), state=('clear',)).items()
}
