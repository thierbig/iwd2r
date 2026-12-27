"""0x4D5B90 CUIControlSlider::CUIControlSlider, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 54 of the 55
basic blocks of the original.  The UTIL_ASSERT at 0x4D5BF8 fires by
pinning arg1 (panel) to NULL, and the NULL arms of the two inlined
SetResRef sequences (0x4D5E2C, 0x4D5EF7) fire by pinning all three
CDimm::GetResObject stubs to NULL.
Unreached: 0x4D5C0E is the dead add-esp,0x10 tail behind noreturn
UtilAssert 0x780C00.

neg-plain drives the plain arm with every CHU SHORT field negative:
0x4D5C80/0x4D5C82 (xor eax,eax; mov ax,[edi+0x24]) and the four
xor+mov reg16 loads at 0x4D5CF5-0x4D5D09 zero-extend them into the int
members (0x0000FFFD), which the pre-fix sign-extended assignment got
wrong.  neg-doubled drives the double-size arm (0x4D5C56 mov
ax,[edi+0x24]; shl eax,1 and 0x4D5CBA-0x4D5CD8) by pinning the drawn
this.m_pPanel.m_pManager.m_bDoubleSize chain to 1 -- the ctor reads the
drawn chain, not the panel argument, because the case stubs the
CUIControlBase base ctor that would store the argument into this+0x6.
req-cancel fires the CRes::CancelRequest call at 0x4D5EA7 on
m_vcKnob.m_header (the CResHelper<CResCellHeader,1100> raw cells:
bLoading 0x1BA, pRes 0x1BE, cResRef 0x1C2) by loading that header
helper and making the knob ref differ from it; a fresh ctor leaves
bLoading 0, which is why the search alone never reached it.
"""
import world

CASE = world.case(0x4D5B90, 1002, 'CUIControlSlider', 'CUIControlSlider::CUIControlSlider')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 30, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 5, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    # __LINE__: 1016 UTIL_ASSERT(panel != NULL && controlInfo != NULL).
    'assert-1016': {'seed': 2, 'set': {'arg1': 0}},
    # CDimm::GetResObject (0x786DF0) NULL arms of the two inlined SetResRef
    # sequences (background 0x4D5E2C, knob 0x4D5EF7).
    'req-null': {'seed': 2, 'set': {
        'GetResObject#0.ret': 0,
        'GetResObject#1.ret': 0,
        'GetResObject#2.ret': 0,
    }},
    # Plain arm with every CHU SHORT field negative: 0x4D5C80/0x4D5C82 and
    # 0x4D5CF5-0x4D5D09 zero-extend into the int members.
    'neg-plain': {'seed': 2, 'set': {
        'arg1.0x24': 0xFFFD,
        'arg1.0x26': 0xFFFE,
        'arg1.0x2c': 0xFFFE,
        'arg1.0x2e': 0xFFF7,
        'arg1.0x30': 0xFFFD,
        'arg1.0x32': 0xFFF6,
    }},
    # Double-size arm via the drawn manager chain (flag read at [mgr+0xaa]).
    'neg-doubled': {'seed': 2, 'set': {
        'this.m_pPanel.m_pManager.m_bDoubleSize': 1,
        'arg1.0x24': 0xFFFD,
        'arg1.0x26': 0xFFFE,
        'arg1.0x2c': 0xFFFE,
        'arg1.0x2e': 0xFFF7,
        'arg1.0x30': 0xFFFD,
        'arg1.0x32': 0xFFF6,
    }},
    # 0x4D5EA1 calls CRes::CancelRequest on m_vcKnob.m_header (the
    # CResHelper<CResCellHeader,1100> raw cells at 0x1BA/0x1BE/0x1C2) when the
    # new knob ref differs from a still-loading m_header request: bLoading
    # must be 1, pRes a live CRes and cResRef nonempty and different from the
    # ref built from controlInfo+0x16.
    'req-cancel': {'seed': 2, 'set': {
        'this.m_vcKnob.m_header.0x0': 1,
        'this.m_vcKnob.m_header.0x4': '&knobres:CRes',
        'this.m_vcKnob.m_header.0x8': 0x11111113,
        'this.m_vcKnob.m_header.0xc': 0x11111114,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
