"""0x4B79A0 CGameEffectImmunityToEffect::ApplyEffect(this, CGameSprite*).

Immune to the effect number in the flags.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B79A0, 'CGameEffectImmunityToEffect')


def tune(m, inp, addrs):
    """The planted immunity is compared by its two filter flags; the effect
    description by its number and flags, all the original sets of it."""
    from effect_table import struct
    for spec in m.stubs.values():
        if spec['name'] == 'DecodeEffect':
            act = spec['action']
            spec['action'] = lambda mc, raw, act=act: (
                act(mc, raw)[0], [struct.unpack('<H', mc.uc.mem_read(raw[0], 2))[0], 0] + act(mc, raw)[1][1:])


build = t.builder(CASE, tune)

SETS = t.grid(flags=(25, 142, 0x10005), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',))
