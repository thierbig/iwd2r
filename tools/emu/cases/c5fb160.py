"""0x5FB160 CScreenConnection::OnKeyDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 30 of the 32
basic blocks of the original. No set reaches 0x5FB25A and 0x5FB264: with a NULL current video mode the exe calls PrintScreen through a NULL vtable (xor ecx,ecx; mov edx,[ecx] at 0x5FB25C) and faults; exe-hostile, both sides crash.
"""
import world

CASE = world.case(0x5FB160, 284, 'CScreenConnection', 'CScreenConnection::OnKeyDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_pVirtualKeysFlags[1]': 44}, 'fix': {}},
    'draw-1': {'seed': 4, 'fix': {}},
    'draw-2': {'seed': 1, 'set': {'chitin.cImm.field_128': 2}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {}},
    'draw-4': {'seed': 24, 'fix': {}},
    'draw-5': {'seed': 24, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 23, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
