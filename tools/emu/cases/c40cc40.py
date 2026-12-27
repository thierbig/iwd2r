"""0x40CC40 CAIObjectType::Equal, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach all 11
basic blocks of the original: draw-0..2 mismatch some field early
(the false exit), draw-3 pins every compared field of both objects
to the same value and walks the whole equal chain to the TRUE return
(m_nEnemyAlly/general/race/subrace bytes 0x4-0x7, m_nClassMask 0x18,
m_nSpecific/gender/alignment 0x13/0x15/0x14, m_nInstance dword 0x0a).
"""
import world

CASE = world.case(0x40CC40, 89, 'CAIObjectType', 'CAIObjectType::Equal', clean=True)

SETS = {
    'draw-0': {'seed': 434},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 434, 'set': {
        'this.m_nEnemyAlly': 5, 'arg0.m_nEnemyAlly': 5,
        'this.m_nGeneral': 6, 'arg0.m_nGeneral': 6,
        'this.m_nRace': 7, 'arg0.m_nRace': 7,
        'this.m_nSubRace': 8, 'arg0.m_nSubRace': 8,
        'this.m_nClassMask': 0x200, 'arg0.m_nClassMask': 0x200,
        'this.m_nSpecific': 9, 'arg0.m_nSpecific': 9,
        'this.m_nGender': 10, 'arg0.m_nGender': 10,
        'this.m_nAlignment': 11, 'arg0.m_nAlignment': 11,
        'this.m_nInstance': 12, 'arg0.m_nInstance': 12,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
