"""0x717620 CGameSprite::GetInternalButtonList, in a made-up world (tools/emu/world.py).

5 sets: 4 found by the search in that module, plus new-0-null, which pins
new#0.ret: 0 behind an empty m_internalButtonList.  The exe checks the 0x1c
list allocation with cmp esi,ebx / je 0x71766d, and the arm only stores NULL
into [esp+0x10] and falls through into the walk; with the member list NULL
the walk exits at 0x717837 and returns that NULL.  They reach 33 of the 34
basic blocks.  The last, 0x71773a (the per-node 0x3c new failing, xor esi,esi),
has no legal set: the exe falls through into the copy and calls
CString::operator= 0x78ac30 with a NULL this at 0x717748, so the original
faults and the verdict is ERROR - not a set this case may carry.  (The
FIXME node built at 0x71779e..0x717833 after the walk and never appended is
reached by the draw sets and matches ours.)
"""
import world

CASE = world.case(0x717620, 558, 'CGameSprite', 'CGameSprite::GetInternalButtonList', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0, 'set': {'this.m_internalButtonList': 0}},
    'draw-2': {'seed': 10},
    'draw-3': {'seed': 13},
    'new-0-null': {'seed': 0, 'set': {'this.m_internalButtonList': 0, 'new#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
