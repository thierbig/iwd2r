"""0x641270 CScreenMap::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 55 of the 81
basic blocks of the original.
No set reaches 0x64137E, 0x641390 (CGameObjectArray::GetShare), 0x6413DB,
0x6413EB (CUIPanel::GetControl), 0x6413F7, 0x6413FE, 0x641405, 0x64140C,
0x641417, 0x641434, 0x641446 (CGameObjectArray::ReleaseShare), 0x64155D,
0x64156F (CGameObjectArray::GetShare), 0x6415B6
(CUIControlButtonMapAreaMap::sub_642C90) and 12 further blocks.

Without the fix (0x641607 and 0x641691, every party member is given back) the
set draw-1 differs.
"""
import world

CASE = world.case(0x641270, 1062, 'CScreenMap', 'CScreenMap::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 2, 'set': {'chitin.m_pObjectGame.m_nCharacters': 6406}},
    'draw-1': {'seed': 10, 'set': {'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 13},
    'draw-5': {'seed': 19},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
