"""0x63F960 CScreenMap::CScreenMap, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 100 of the 100
basic blocks of the original.

CKeyInfo::CKeyInfo runs for real on both sides, so the final state holds
every m_pVirtualKeys slot's keyCode / repeatDelay / repeatRate: the 90
entries land in the right slots (the original builds entry 0 in place,
then pipelined: slot k is copied after the call for k + 1), and a zero
delay or rate argument takes chitin's m_nKeyboardDelay / m_nKeyboardSpeed
(0x7B5611, 0x7B5628). With a stubbed ctor the slots only showed zeros.
"""
import world

CASE = world.case(0x63F960, 3116, 'CScreenMap', 'CScreenMap::CScreenMap', real=('CKeyInfo::CKeyInfo',))

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-2': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
