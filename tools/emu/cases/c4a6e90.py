"""0x4A6E90 CGameEffectColorGlowPulse::ApplyEffect(this, CGameSprite*).

The glow goes to the animation and to the list in the derived stats; range 255 is
the whole creature; a weapon range of an off-hand weapon becomes the shield's.  The period is the
high word of the flags.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A6E90, 'CGameEffectColorGlowPulse')
build = t.builder(CASE)

SETS = {
    f'{n}-off{q}': {**s, 'raw': {0xA0: (4, 35)}, 'ret': {'OffHandSlot': q}}
    for q in (35, 36)
    for n, s in t.grid(flags=(0x1E00FF, 0x1E0011, 0x050013, 0, 0x120025, 0x1FF00FF), amounts=(0x11223300, 0x00000000, 0x2A0B0CFF),
                       durations=(1,), secondary=(1,), state=('clear',)).items()
}
