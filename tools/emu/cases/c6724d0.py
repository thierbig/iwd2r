"""0x6724D0 CScreenStore::OnPortraitLClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 84 of the 115
basic blocks of the original. Unreached: 0x6727AD is an exe assert-failure
arm (call 0x780C00 with 0x410). The rest are data arms the search could not
open: 0x67250F needs [eax+0x20]==5 (control-type check, 0x672505),
0x672518 follows the helper call at 0x672513, 0x672576/0x67258A are loop
arms, 0x6726BD/0x6726FD are the xor-eax else-arms of byte stores, and
0x6727CE-0x672805 walk a party-linked-list aggregation into [esi+0x4f8].
"""
import world

CASE = world.case(0x6724D0, 1325, 'CScreenStore', 'CScreenStore::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 31},
    'draw-1': {'seed': 55, 'set': {
        'this.m_pMainPanel.m_nID': 2,
        'GetShare#1.ret': 3,
        'InvalidateRect#0.ret': 0,
    }},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 14},
    'draw-5': {'seed': 1, 'set': {'this.m_pMainPanel': 0}},
    'draw-6': {'seed': 1, 'set': {
        'this.m_pMainPanel.m_nID': 1,
        'GetShare#0.ret': 4,
        'InvalidateRect#0.ret': 1,
    }},
    'draw-7': {'seed': 33},
    'draw-8': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
