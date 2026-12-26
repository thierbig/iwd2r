"""0x647400 CScreenMovies::OnKeyDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 25
basic blocks of the original.
No set reaches the assertion at 0x6474A2. No set reaches 0x647420
(CUIManager::OnKeyDown), 0x6474E1, 0x6474FD.
"""
import world

CASE = world.case(0x647400, 257, 'CScreenMovies', 'CScreenMovies::OnKeyDown')

SETS = {
    'draw-0': {'seed': 19, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 27}},
    'draw-1': {'seed': 923, 'set': {'arg0': 1, 'OnKeyDown#0.ret': 0, 'this.m_pVirtualKeysFlags[0]': 44}},
    'draw-2': {'seed': 0, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 9}},
    'draw-3': {'seed': 19, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_pMovies': 0,
    }},
    'draw-4': {'seed': 2, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 9}},
    'draw-5': {'seed': 4, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
