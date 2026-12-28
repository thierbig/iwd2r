"""0x48C800 CGameEffect::DecodeEffect, in a made-up world (tools/emu/world.py).

One set for each opcode: which class it makes, and with what. Plus the
diceSize == -1 arm (exe 0x48c825 cmp -1 / 0x48c829 store 0, ours
CGameEffect.cpp:266): no opcode-only set can reach it, because every set
shares seed 3 and its filler dword at arg0+0x20 is never -1.  Opcodes
458..519 fall through to the default arm (>457 is beyond the exe's jump
table), which is why they are kept even though the exe dispatches only
0..457: they drive the "Unknown effect id" UtilAssert+NULL return.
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
SETS['diceSize-neg1'] = {'seed': 3, 'set': {'arg0.0x0': 1, 'arg0.0x20': -1}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
