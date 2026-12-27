"""0x494090 CGameEffectDamage::Copy, in a made-up world (tools/emu/world.py).

4 sets: three plain draws (all of which draw the fresh copy's m_special
as 0, so the derived-ctor fixup that the original inlines at +0x64..+0x78
- test eax,eax; jne +0x7c; mov DWORD [edi+0x44],0xffffffff - fires and
ours matches through its ctor's `if (m_special == 0) m_special = -1;`),
plus one that pins m_special nonzero so the passthrough arm (jne taken,
no store) is covered too. They reach 11 of the 13 basic blocks of the
original; the missed two are the failed-new arm and the null-this guard.
"""
import world

CASE = world.case(0x494090, 180, 'CGameEffectDamage', 'CGameEffectDamage::Copy', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'new#0.m_special': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
