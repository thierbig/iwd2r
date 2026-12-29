"""0x6926A0 CScreenWorld::HideInterface, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
0x692736 is a fault-only arm: it needs m_gameAreas[visibleArea] == NULL,
and 4 instructions later 0x692788 calls CInfinity::GetViewPosition 0x5cecb0
with ecx = NULL+0x4cc, whose first instruction `mov eax,[ecx+0x40]` faults
(world.py scores such runs NULL, "no contract", and NULL sets count no
blocks; ours faults identically -- same array read, same bare nNewX load).
"""
import world

CASE = world.case(0x6926A0, 426, 'CScreenWorld', 'CScreenWorld::HideInterface')

SETS = {
    'draw-0': {'seed': 4, 'set': {'chitin.m_pObjectGame.m_visibleArea': 0}},
    'draw-1': {'seed': 926, 'set': {'chitin.m_pObjectGame.m_visibleArea': 0}},
    'draw-2': {'seed': 6, 'set': {'chitin.m_pObjectGame.m_visibleArea': 11}},
    'draw-3': {'seed': 18, 'set': {'chitin.m_pObjectGame.m_visibleArea': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
