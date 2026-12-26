"""0x642C90 CUIControlButtonMapAreaMap::sub_642C90, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x642C90, 265, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::sub_642C90')

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'this.field_71E': 1,
        'IsOver#0.ret': 0,
        'arg0.m_pArea': '&area:CGameArea*',
        'this.m_pArea': '&area:CGameArea*',
    }},
    'draw-1': {'seed': 21, 'set': {
        'this.field_71E': 1,
        'IsOver#0.ret': 1,
        'arg0.m_pArea': '&area:CGameArea*',
        'this.m_pArea': '&area:CGameArea*',
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.field_71E': 1,
        'IsOver#0.ret': 0,
        'arg0.m_pArea': '&area:CGameArea*',
        'this.m_pArea': 0,
    }},
    'draw-3': {'seed': 6, 'set': {
        'this.field_71E': 1,
        'IsOver#0.ret': 0,
        'arg0.m_pArea': '&area:CGameArea*',
        'this.m_pArea': '&area:CGameArea*',
    }},
    'draw-4': {'seed': 11, 'set': {
        'this.field_71E': 1,
        'IsOver#0.ret': 1,
        'arg0.m_pArea': '&area:CGameArea*',
        'this.m_pArea': '&area:CGameArea*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
