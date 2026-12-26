"""0x6428D0 CUIControlButtonMapAreaMap::CUIControlButtonMapAreaMap, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 20 of the 26
basic blocks of the original.
No set reaches 0x642A20 (CDimm::GetResObject), 0x642A3D, 0x642A41
(CResRef::operator=), 0x642A58, 0x642A5A (CRes::Request), 0x642A71
(CResRef::operator=).

Without the fix (commit 07931df1a) the sets draw-0, draw-2 differ.
"""
import world

CASE = world.case(0x6428D0, 595, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::CUIControlButtonMapAreaMap')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 3, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 4, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
