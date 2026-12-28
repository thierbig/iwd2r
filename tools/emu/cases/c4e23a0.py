"""0x4E23A0 CUIControlTextDisplay::HighlightItem, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original (measured).
'walk' pins the first walked string's m_posBoss (CDisplayString raw cell
0x8) to the node n1's own address, so the head-scan compare at 0x4E23CF
passes, the color stores at 0x4E23DA run, and the walk advances through
0x4E2402 to string n2 before exiting at 0x4E240E. The pin value is n1's
address in a fresh registry (slot 3 = 0x20030100); walk runs first in
SETS for that, and if the registry has drifted the pin simply misses and
the set still runs EQUAL, without the loop. 'null' passes
posBossItem NULL with m_posHighlightedItem set, firing the assertion at
0x4E23B3. No set reaches 0x4E23C8, the dead `add esp,0x10` behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x4E23A0, 126, 'CUIControlTextDisplay', 'CUIControlTextDisplay::HighlightItem')

SETS = {
    'walk': {'seed': 2, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n1.data.0x8': 0x20030100,
    }},
    'draw-0': {'seed': 1, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
    'null': {'seed': 1, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'arg0': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
