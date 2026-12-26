"""0x588570 CInfButtonArray::sub_588570, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 18 of the 20
basic blocks of the original.
No set reaches 0x588610 (CGameSprite::ReadySpell), 0x588622.
"""
import world

CASE = world.case(0x588570, 271, None, 'CInfButtonArray::sub_588570')

SETS = {
    'draw-0': {'seed': 4, 'set': {'GetDeny#0.ret': 4}},
    'draw-1': {'seed': 25},
    'draw-2': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_group.m_memberList.count': 2, 'arg1': 3}},
    'draw-3': {'seed': 22},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_group.m_memberList.count': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
