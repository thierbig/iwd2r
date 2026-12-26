"""0x694620 CScreenWorld::LeaveAreaLuaPanic, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 53 of the 57
basic blocks of the original.
No set reaches the assertion at 0x69465F. No set reaches 0x6946AF, 0x6946C1.

Left out: a local player number of -1, which the original hands on as 255.
"""
import world

CASE = world.case(0x694620, 1207, 'CScreenWorld', 'CScreenWorld::LeaveAreaLuaPanic')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetShare#4.ret': 5}},
    'draw-1': {'seed': 19},
    'draw-2': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
