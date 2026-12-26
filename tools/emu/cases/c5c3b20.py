"""0x5C3B20 CInfGame::LeaveAreaLUA, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 90 of the 215
basic blocks of the original.
"""
import world

CASE = world.case(0x5C3B20, 4001, 'CInfGame', 'CInfGame::LeaveAreaLUA', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 18},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 18, 'set': {'sub_5872C0#0.ret': 10, 'CGameSprite->GetTerrainTable#0.ret': 6}},
    'draw-3': {'seed': 18, 'set': {'sub_59FA00#1.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
