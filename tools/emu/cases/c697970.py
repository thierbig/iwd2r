"""0x697970 CUIControlButtonClock::CUIControlButtonClock, in a made-up world (tools/emu/world.py).

6 sets. The original search's 5 reach 37 of the 43 basic blocks;
resref-equal lifts that to 39: it plants this.m_vcGear.cResRef ==
CResRef("CGEAR") (and the header ref's two dwords raw -- m_header is a
CResHelper<CResCellHeader,1100> template that leaves() does not descend
into, so its cells draw as dwords 'm_header.0x0'..) so the two inlined
CResRef compares at 0x6979FE / 0x697ADA take the dword0-equal arms
0x697A0C / 0x697AE4 and join at 0x697AD0 / 0x697BA8 -- the exe un-inlined
CResHelper::SetResRef here (src/CVidCell.cpp:4493 calls it instead; the
compare arms read bLoading@+0xa4, pRes@+0xa8, cResRef@+0xac of the base
CResHelper, and m_header's at +0xb8/+0xbc, src/CRes.h:68).
Unreachable in-world: 0x697A56/0x697A6D and 0x697B2E/0x697B45 -- the
CResRef::operator=("") arms fire only when the new ref equals "",
but the new ref is the constant temporary CResRef("CGEAR") built at
0x6979CF, so operator== is false every run (cf. 0x673170's 0x673215).
"""
import world

CASE = world.case(0x697970, 651, 'CUIControlButtonClock', 'CUIControlButtonClock::CUIControlButtonClock')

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
    'draw-2': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#1.ret': 0,
    }},
    'draw-3': {'seed': 18, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 27, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'resref-equal': {'seed': 31, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'this.m_vcGear.cResRef': b'CGEAR\x00\x00\x00',
        # m_header is a CResHelper<CResCellHeader,1100> template: leaves()
        # does not descend into it, its cells draw as raw dwords
        # ('m_header.0x0'..) -- so pin the ref's dword0 ("CGEA") directly.
        'this.m_vcGear.m_header.0x8': 0x41454743,   # 'CGEA'
        'this.m_vcGear.m_header.0xc': 0x00000052,   # 'R'
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
