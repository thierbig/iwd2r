"""0x5BC450 CInfGame::UseMagicOnObject, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 90 of the 90
basic blocks of the original.
"""
import world

CASE = world.case(0x5BC450, 2533, 'CInfGame', 'CInfGame::UseMagicOnObject', clean=True)

SETS = {
    'draw-0': {'seed': 907, 'set': {'GetDeny#0.ret': 4}},
    'draw-1': {'seed': 16},
    'draw-2': {'seed': 16, 'set': {'GetDeny#0.out2.m_currentUseButton.m_abilityId.m_itemType': 3}},
    'draw-3': {'seed': 22},
    'draw-4': {'seed': 11},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 11, 'set': {'GetDeny#0.ret': 4, 'arg0': 3, 'this.m_group.m_memberList.count': 1}},
    'draw-7': {'seed': 1},
    # field_1E is unsigned: DIFF while ours read it as a signed char
    'class-byte-254': {'seed': 354, 'set': {'GetDeny#0.out2.m_currentUseButton.m_abilityId.field_1E': 254}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
