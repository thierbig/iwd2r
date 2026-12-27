"""0x70AFD0 CGameSprite::Marshal, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 47 of the 51
basic blocks of the original.
"""
import world

CASE = world.case(0x70AFD0, 787, 'CGameSprite', 'CGameSprite::Marshal', ours=('map', '?Marshal@CGameSprite@@QAEXPAPAVCAreaFileCreature@@@Z'), clean=True, plain=True)

SETS = {
    'draw-0': {'seed': 7, 'set': {'this.m_pos.0': 900, 'this.m_pos.4': -101}},
    'draw-1': {'seed': 0, 'set': {'this.m_pos.0': 99999, 'this.m_pos.4': 99999, 'this.m_pArea': 0}},
    'draw-2': {'seed': 3, 'set': {'this.m_pos.0': -101, 'this.m_pos.4': -100, 'this.m_special3Script': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pos.0': 99999, 'this.m_pos.4': 99999, 'this.m_movementScript': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_pos.0': 99999, 'this.m_pos.4': 99999, 'this.m_special2Script': 0}},
    'draw-5': {'seed': 0, 'set': {
        'this.m_pos.0': 99999,
        'this.m_pos.4': 99999,
        'this.m_combatScript': 0,
        'this.m_pArea': None,
    }},
    'draw-6': {'seed': 0, 'set': {'this.m_pos.0': 99999, 'this.m_pos.4': 99999, 'this.m_teamScript': 0}},
    'draw-7': {'seed': 0, 'set': {'this.m_pos.0': 99999, 'this.m_pos.4': 99999, 'this.m_overrideScript': 0}},
    'draw-8': {'seed': 3, 'set': {'this.m_pos.0': -101, 'this.m_pos.4': -100, 'this.m_special1Script': 0}},
    'draw-9': {'seed': 0, 'set': {'this.m_pos.0': 99999, 'this.m_pos.4': 99999}},
    'draw-10': {'seed': 1, 'set': {'this.m_pos.0': 0, 'this.m_pos.4': -100}},
    # A NULL CAreaFileCreature* outrun: the entry guard's assert arm at
    # 0x70b01a (ObjCreature.cpp 11809), which the draws never take because
    # they hand the function a real output slot.
    'null-pp': {'seed': 4, 'set': {'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
