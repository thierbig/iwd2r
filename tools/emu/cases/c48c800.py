"""0x48C800 CGameEffect::DecodeEffect, in a made-up world (tools/emu/world.py).

One set for each opcode: which class it makes, and with what.
"""
import world

CASE = world.case(0x48C800, 25776, None, 'CGameEffect::DecodeEffect', clean=True,
                  # one side has these inlined
                  real=('CGameEffectCharm::CGameEffectCharm', 'CGameEffectPanic::CGameEffectPanic',
                        'CGameEffectSleep::CGameEffectSleep',
                        'CGameEffectHoldCreature::CGameEffectHoldCreature',
                        'IcewindCGameEffectCastingGlow::IcewindCGameEffectCastingGlow',
                        'CGameEffectDeath::CGameEffectDeath'))

SETS = {f'opcode-{n}': {'seed': 3, 'set': {'arg0.0x0': n}} for n in range(0, 520)}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
