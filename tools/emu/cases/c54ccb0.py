"""0x54CCB0 CStore::InvalidateStore, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 57
basic blocks of the original. Unreached: 0x54CCF8 0x54CD0A 0x54CD10 0x54CD29 0x54CDC6 are dead arms - the ctor at 0x40FAD0 zeroes the compared local (mov [esi+0x4],0 at 0x40FAED, mov [esi],0 at 0x40FAFA). 0x54CD42-0x54CD95 need CDimm::GetResObject (0x786DF0) to return a live CRes; the emu world has no key-table entries.
"""
import world

CASE = world.case(0x54CCB0, 712, None, 'CStore::InvalidateStore', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0, 'set': {'GetResObject#0.ret': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
