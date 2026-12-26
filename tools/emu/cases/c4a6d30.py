"""0x4A6D30 CGameEffectColorGlowSolid::ApplyEffect(this, CGameSprite*).

The glow goes to the animation and to the list in the derived stats; range 255 is
the whole creature; a weapon range of an off-hand weapon becomes the shield's.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A6D30, 'CGameEffectColorGlowSolid')
build = t.builder(CASE)

SETS = {
    f'{n}-off{q}': {**s, 'raw': {0xA0: (4, 35)}, 'ret': {'OffHandSlot': q}}
    for q in (35, 36)
    for n, s in t.grid(flags=(0xFF, 0x11, 0x13, 0, 0x25), amounts=(0x11223300, 0x00000000, 0x2A0B0CFF),
                       durations=(1,), secondary=(1,), state=('clear',)).items()
}
