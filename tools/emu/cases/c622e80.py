"""0x622E80 CUIControlScrollBarCharGenFeats::OnScroll, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 12 of the 15
basic blocks of the original.
assert-nocreatechar fires the __LINE__ 17253 assert at 0x622E93
(m_pEngineCreateChar NULL); neg-divisor drives field_142 negative so the
idiv result is negative and the clamp arm at 0x622EE3 fires. Missed:
0x622EA8 and 0x622F1F are dead `add esp,0x10` tails behind the noreturn
UtilAssert 0x780C00; 0x622F0A is the UpdateScrollBar assert (inlined here,
__LINE__ 17183) re-checking the same global the entry assert already
proved non-NULL -- structurally dead in this world.
"""
import world

CASE = world.case(0x622E80, 194, 'CUIControlScrollBarCharGenFeats', 'CUIControlScrollBarCharGenFeats::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'assert-nocreatechar': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
    'neg-divisor': {'seed': 0, 'set': {'this.field_142': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
