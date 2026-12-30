"""0x48C800 CGameEffect::DecodeEffect, in a made-up world (tools/emu/world.py).

One set for each opcode: which class it makes, and with what. Plus the
diceSize == -1 arm (exe 0x48c825 cmp -1 / 0x48c829 store 0, ours
CGameEffect.cpp:266): no opcode-only set can reach it, because every set
shares seed 3 and its filler dword at arg0+0x20 is never -1.  Opcodes
458..519 fall through to the default arm (>457 is beyond the exe's jump
table), which is why they are kept even though the exe dispatches only
0..457: they drive the "Unknown effect id" UtilAssert+NULL return
(exe 0x492c44, "Unknown effect id:  %d" @0x8a9f70, UtilAssert line 1744,
file C:\\Projects\\Icewind2\\src\\Baldur\\CGameEffect.cpp).  The default arm
also owns 299..399 (table entries straight to 0x492c44; ours has no case
labels there) and the seven not-supported opcodes 84/85/115/127/137/155/156
map to their own per-opcode UtilAssert+NULL blocks, not to the default
block -- exe lines 890/894/988/1025/1056/818/822, ours' pinned comments.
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

SETS = {f'opcode-{n}': {'seed': 3, 'set': {'arg0.0x0': n}} for n in range(0, 520)}
SETS['diceSize-neg1'] = {'seed': 3, 'set': {'arg0.0x0': 1, 'arg0.0x20': -1}}
SETS['opcode-12-special0'] = {'seed': 3, 'set': {'arg0.0x0': 12, 'arg0.0x2C': 0}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
