"""0x6265E0 CScreenInventory::SetErrorString, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6265E0, 247, 'CScreenInventory', 'CScreenInventory::SetErrorString')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineInventory': '&chitin.pActiveEngine'}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineInventory': '&chitin.pActiveEngine'}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineInventory': '&chitin.pActiveEngine'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
