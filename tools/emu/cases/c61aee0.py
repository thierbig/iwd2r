"""0x61AEE0 CUIControlButtonCharGenAlignmentSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 36 of the 39
basic blocks of the original.  assert-id0 plants m_nID 0 and drives the
assert at 0x61AFC6 (EQUAL(assert)).
0x61B04A stays unreachable: the second switch re-tests the same
this->m_nID with nothing writing it in between, so its default is dead
in the original too; 0x61AFDC/0x61AFDF and 0x61B060/0x61B063 are dead
tails behind the noreturn UtilAssert 0x780C00.
The switch tables at 0x61B0D4/0x61B0F8 are indexed by m_nID-2 (entries
NOT in address order): both map arm-for-arm onto ours' GetAlignment and
strDescription switches.
"""
import world

CASE = world.case(0x61AEE0, 498, 'CUIControlButtonCharGenAlignmentSelection', 'CUIControlButtonCharGenAlignmentSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 9}},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 4}},
    'draw-2': {'seed': 4, 'set': {'this.m_nID': 2}},
    'draw-3': {'seed': 5, 'set': {'this.m_nID': 5}},
    'draw-4': {'seed': 7, 'set': {'this.m_nID': 6}},
    'draw-5': {'seed': 13, 'set': {'this.m_nID': 3}},
    'draw-6': {'seed': 23, 'set': {'this.m_nID': 10}},
    'draw-7': {'seed': 26, 'set': {'this.m_nID': 8}},
    'draw-8': {'seed': 34, 'set': {'this.m_nID': 7}},
    'draw-9': {'seed': 34, 'set': {'this.m_nID': 7, 'GetDeny#0.ret': 4}},
    'draw-10': {'seed': 3, 'set': {'this.m_nID': 4}},
    'draw-11': {'seed': 6, 'set': {'this.m_nID': 9}},
    'assert-id0': {'seed': 40, 'set': {'this.m_nID': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
