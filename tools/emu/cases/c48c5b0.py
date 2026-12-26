"""0x48C5B0 CGameEffect::Compare(this, CGameSprite*).

Two effects are the same when eleven fields are.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x48C5B0, 'CGameEffect', name='Compare', sig='QAEHABV1@@Z', sprite='other')
FIELDS = {o: (4, 0x30 + o) for o in range(0xC, 0x130, 4)}
# the sprite's place on the stack holds the other effect
COMMON = {'eff': {}, 'spr': {}, 'raw': FIELDS, 'sraw': FIELDS}
build = t.builder(CASE)

SETS = {
    'same': COMMON, **{f'other-{o:x}': {**COMMON, 'sraw': {**COMMON['sraw'], o: (1, 0x7E)}} for o in range(0xC, 0x130, 2)}
}
