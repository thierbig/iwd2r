"""0x715BD0 CGameSprite::GetInnateQuickButtons, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 78 of the 181
basic blocks of the original.
"""
import world

CASE = world.case(0x715BD0, 2411, 'CGameSprite', 'CGameSprite::GetInnateQuickButtons', clean=True)

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 1, 'set': {'GetAbilityCount#0.ret': 17}},
    'draw-2': {'seed': 352},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 9, 'set': {
        'GetAbility#1.ret': 17,
        'this.m_innateSpells.m_List.items.0x4': 2,
        'GetAbilityCount#1.ret': 2,
    }},
    'draw-7': {'seed': 9, 'set': {
        'this.m_shapeshifts.m_List.items.0x14': 2,
        'this.m_innateSpells.m_List.items.0x0': 3,
        'this.m_innateSpells.m_List.count': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
