"""0x4B3840 CGameEffectAlignmentReversal::ApplyEffect(this, CGameSprite*).

The three object types get the mirrored alignment; a permanent effect stores
the start type too, built from the live one (0x4B38C9).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B3840, 'CGameEffectAlignmentReversal')
build = t.builder(CASE)

SETS = {
    f'{n}-align{a:x}': {**s, 'sraw': {0x20 + 0x15: (1, a), 0x3DFA + 0x15: (1, b), 0x3E36 + 0x15: (1, 0x11)}}
    for a, b in ((0x11, 0x33), (0x12, 0x32), (0x13, 0x31), (0x21, 0x23), (0x22, 0x22), (0x23, 0x21), (0x31, 0x13),
                 (0x32, 0x12), (0x33, 0x11), (0, 0))
    for n, s in t.grid(flags=(0, 0x32), amounts=(5,), secondary=(1,), state=('clear',)).items()
}
