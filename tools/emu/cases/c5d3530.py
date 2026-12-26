"""0x5D3530 CScreenChapter::OnKeyDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 19
basic blocks of the original.
No set reaches 0x5D354C (CUIManager::OnKeyDown), 0x5D3587, 0x5D3591, 0x5D35B8.
"""
import world

CASE = world.case(0x5D3530, 140, 'CScreenChapter', 'CScreenChapter::OnKeyDown')

SETS = {
    'draw-0': {'seed': 5, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 9}},
    'draw-1': {'seed': 602, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 117}},
    'draw-2': {'seed': 10, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 48}},
    'draw-3': {'seed': 30, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 77}},
    'draw-4': {'seed': 0, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 48}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
