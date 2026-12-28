"""0x61ACC0 CUIControlButtonCharGenAlignmentSelection::CUIControlButtonCharGenAlignmentSelection, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 19 of the 20
basic blocks of the original.
No set reaches 0x61AD8E, the dead `add esp,0x10` behind the noreturn
UtilAssert 0x780C00 in the switch-default arm.
The m_nID pins drive the jump-table switch (exe table 0x61ADF0,
indexed by m_nID-2): id-5 reaches 0x61AD40 (strref 7188, Fetch
arg 0x1c14) and id-10 reaches 0x61AD71 (strref 7190, Fetch
arg 0x1c16); the pins need a seed to survive the CUIControlButton3State
base-ctor chain (seedless runs leave m_nID out of range and both sides
hit the UtilAssert default, __LINE__ 11857).
"""
import world

CASE = world.case(0x61ACC0, 304, 'CUIControlButtonCharGenAlignmentSelection', 'CUIControlButtonCharGenAlignmentSelection::CUIControlButtonCharGenAlignmentSelection')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 25},
    'draw-5': {'seed': 0, 'set': {'this.m_nID': 6}},
    'draw-6': {'seed': 12, 'set': {'this.m_nID': 9}},
    'draw-7': {'seed': 25, 'set': {'this.m_nID': 4}},
    'draw-8': {'seed': 11},
    'draw-9': {'seed': 14},
    'id-5': {'seed': 0, 'set': {'this.m_nID': 5}},
    'id-10': {'seed': 0, 'set': {'this.m_nID': 10}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
