"""0x4D5B90 CUIControlSlider::CUIControlSlider, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 53 of the 55
basic blocks of the original.  The UTIL_ASSERT at 0x4D5BF8 fires by
pinning arg1 (panel) to NULL, and the NULL arms of the two inlined
SetResRef sequences (0x4D5E2C, 0x4D5EF7) fire by pinning all three
CDimm::GetResObject stubs to NULL.
Unreached: 0x4D5C0E is the dead add-esp,0x10 tail behind noreturn
UtilAssert 0x780C00.  0x4D5EA1 (CRes::CancelRequest) needs a previous
res request on the member, which a fresh ctor never has.

Left out: negative frame sizes doubled for the double-size screen (no such
frame).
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
