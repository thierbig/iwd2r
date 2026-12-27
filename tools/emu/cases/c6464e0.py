"""0x6464E0 CUIControlButtonMapNoteFlagChoice::CUIControlButtonMapNoteFlagChoice, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 38 of the 43
basic blocks of the original.
resref-match pins this.m_cVidCell.cResRef (this+0xFE, the
CResHelper<CResCell, 1000> member at CVidCell+0xAC) to b'FLAG1\0\0\0', so
the ctor's first resref compare (0x646553/0x64655d against the temp
CResRef("FLAG1") from the literal at 0x8a8580) is equal and the skip arm
0x64655F runs (probe: both sides EQUAL, one CancelRequest = group two's
only).
0x6465AA/0x6465C5 and 0x64666C/0x646687 are unreachable by construction:
they guard temp == "" and the temp is CResRef("FLAG1"), never empty, so
CResRef::operator== 0x78ABB0 always returns FALSE there.
0x646621 would need the second helper's cResRef (this+0x10E, inside
CVidCell::m_header, CResHelper<CResCellHeader, 1100> at CVidCell+0xB4)
pinned equal too; world.py names CResHelper members only for whole classes
(world.py:119), not inside the embedded m_header template, so no set
spelling reaches it.

Without the fix (commit 5f2457cc5) the sets draw-0, draw-1, draw-2, draw-3,
draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x6464E0, 654, 'CUIControlButtonMapNoteFlagChoice', 'CUIControlButtonMapNoteFlagChoice::CUIControlButtonMapNoteFlagChoice')

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#0.ret': 0,
    }},
    'draw-2': {'seed': 8, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#1.ret': 0,
    }},
    'draw-4': {'seed': 24, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-5': {'seed': 9, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'resref-match': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'this.m_cVidCell.cResRef': b'FLAG1\x00\x00\x00',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
