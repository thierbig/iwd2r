"""0x61BED0 CUIControlButtonCharGenClassSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 48 of the 53
basic blocks of the original.
assert-12662 pins m_nID 13 (outside the 2..12 every switch handles)
with GetDeny#0.ret 5 (SUCCESS, so the GetClass() path at 0x61BF60 is
entered): the inlined GetClass switch default at 0x61BFA2 fires
assert 12662 (0x3176) on both sides -> EQUAL(assert).
Unreached: 0x61C078 (assert 12562, strDescription switch default) and
0x61C0EB (assert 12596, UpdateHelp switch default) sit behind the
GetClass default in program order, and UtilAssert 0x780C00 is
noreturn in the harness -- once m_nID leaves 2..12 the run ends
there, so both are structurally unreachable. 0x61BFB7, 0x61C08D,
0x61C100 are the add-esp/xor fall-through tails after those assert
calls (only reachable if UtilAssert returned -- never).
"""
import world

CASE = world.case(0x61BED0, 638, 'CUIControlButtonCharGenClassSelection', 'CUIControlButtonCharGenClassSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 5}},
    'draw-1': {'seed': 6, 'set': {'this.m_nID': 4}},
    'draw-2': {'seed': 14, 'set': {'this.m_nID': 7}},
    'draw-3': {'seed': 1, 'set': {'this.m_nID': 10}},
    'draw-4': {'seed': 3, 'set': {'this.m_nID': 2}},
    'draw-5': {'seed': 4, 'set': {'this.m_nID': 9}},
    'draw-6': {'seed': 5, 'set': {'this.m_nID': 3}},
    'draw-7': {'seed': 10, 'set': {'this.m_nID': 12}},
    'draw-8': {'seed': 12, 'set': {'this.m_nID': 6}},
    'draw-9': {'seed': 16, 'set': {'this.m_nID': 8}},
    'draw-10': {'seed': 23, 'set': {'this.m_nID': 11}},
    'draw-11': {'seed': 1, 'set': {'this.m_nID': 10, 'GetDeny#0.ret': 5}},
    'draw-12': {'seed': 7, 'set': {'this.m_nID': 9}},
    'draw-13': {'seed': 8, 'set': {'this.m_nID': 3}},
    'assert-12662': {'seed': 1,
                     'set': {'this.m_nID': 13, 'GetDeny#0.ret': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
