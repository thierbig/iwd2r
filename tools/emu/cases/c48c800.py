"""0x48C800 CGameEffect::DecodeEffect, in a made-up world (tools/emu/world.py).

One set for each opcode: which class it makes, and with what. Plus the
diceSize == -1 arm (exe 0x48c825 cmp -1 / 0x48c829 store 0, ours
CGameEffect.cpp:266): no opcode-only set can reach it, because every set
shares seed 3 and its filler dword at arg0+0x20 is never -1.  The
numbers the exe refuses are left out: the 24 of REFUSED, each with its own
UtilAssert, and those of the default arm (299..399 and above 457, 0x492c44).
Ours makes an effect that does nothing of them (DEVIATION in the source).
opcode-12-special0 drives the taken arm of CGameEffectDamage's
`if (m_special == 0) m_special = -1` (exe 0x48cc7d cmp [ebx+0x44],edi /
0x48cc82 store ebp): seed 3's filler at arg0+0x2C is nonzero, so no
opcode-only set ever takes it.
"""
import world

CASE = world.case(0x48C800, 25776, None, 'CGameEffect::DecodeEffect', clean=True,
                  # one side has these inlined
                  real=('CGameEffectCharm::CGameEffectCharm', 'CGameEffectPanic::CGameEffectPanic',
                        'CGameEffectSleep::CGameEffectSleep',
                        'CGameEffectHoldCreature::CGameEffectHoldCreature',
                        'IcewindCGameEffectCastingGlow::IcewindCGameEffectCastingGlow',
                        'CGameEffectDeath::CGameEffectDeath'))

REFUSED = {84, 85, 115, 127, 137, 155, 156, 234, 237, 240, 242, 243, 245, 246, 248,
           250, 251, 252, 253, 257, 259, 262, 277, 289} | set(range(299, 400))

SETS = {f'opcode-{n}': {'seed': 3, 'set': {'arg0.0x0': n}} for n in range(0, 458) if n not in REFUSED}
SETS['diceSize-neg1'] = {'seed': 3, 'set': {'arg0.0x0': 1, 'arg0.0x20': -1}}
SETS['opcode-12-special0'] = {'seed': 3, 'set': {'arg0.0x0': 12, 'arg0.0x2C': 0}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
