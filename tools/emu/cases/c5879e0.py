"""0x5879E0 CInfButtonArray::CInfButtonArray, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.

Left out: the state stack, a std::deque in the original and a CList in ours.
"""
import world

CASE = world.case(0x5879E0, 402, 'CInfButtonArray', 'CInfButtonArray::CInfButtonArray', skip=('this+0x199e', 'this+0x199f', 'this+0x19a0', 'this+0x19a1', 'this+0x19a2', 'this+0x19a3', 'this+0x19a4', 'this+0x19a5', 'this+0x19a6', 'this+0x19a7', 'this+0x19a8', 'this+0x19a9', 'this+0x19aa', 'this+0x19ab', 'this+0x19ac', 'this+0x19ad', 'this+0x19ae', 'this+0x19af', 'this+0x19b0', 'this+0x19b1', 'this+0x199e', 'this+0x199f', 'this+0x19a0', 'this+0x19a1', 'this+0x19a2', 'this+0x19a3', 'this+0x19a4', 'this+0x19a5', 'this+0x19a6', 'this+0x19a7', 'this+0x19a8', 'this+0x19a9', 'this+0x19aa', 'this+0x19ab', 'this+0x19ac', 'this+0x19ad', 'this+0x19ae', 'this+0x19af', 'this+0x19b0', 'this+0x19b1'))

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
    'draw-7': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
