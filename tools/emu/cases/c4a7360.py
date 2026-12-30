"""0x4A7360 CGameEffectSingleColorPulseAll::ApplyEffect(this, CGameSprite*).

A colour that pulses once: a persistent effect in the creature's list (its
object is compared field by field through the heap).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A7360, 'CGameEffectSingleColorPulseAll')


# undo, colours and kind follow the period without a gap in the original
AT = {'orig': (0x1A, 0x1E), 'ours': (0x1C, 0x20)}


def tune(m, inp, addrs):
    """The persistent effect, field by field."""
    undo, colours = AT[m.side]

    def decode(mc, a):
        d = bytes(mc.uc.mem_read(a, 0x2C))
        return [d[4:0x1A].hex(), d[undo:undo + 4].hex(), d[colours:colours + 10].hex()]
    t.by_content(m, 'AddTail', 0x2C, decode)


build = t.builder(CASE, tune)

SETS = t.grid(flags=(0, 0x1E00FF, 0xFFFF0000), amounts=(0x11223300, 0x2A0B0CFF, -0x7EDCBA99), durations=(1,), secondary=(1,), state=('clear',))
