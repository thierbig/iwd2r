"""0x63A910 CScreenKeymaps::SetKeymap, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63A910, 334, 'CScreenKeymaps', 'CScreenKeymaps::SetKeymap', real=('CInfGame::sub_5A9780',), wide=('arg3',))

SETS = {
    'draw-0': {'seed': 2, 'set': {'arg0': 0, 'arg1': 0, 'arg2': 65, 'arg3': 1}},
    'draw-1': {'seed': 0, 'set': {'arg0': 0, 'arg1': 19, 'arg2': 32, 'arg3': 0}},
    'draw-2': {'seed': 4, 'set': {'arg0': 0, 'arg1': 0, 'arg2': 49, 'arg3': 1}},
    'draw-3': {'seed': 5, 'set': {'arg0': 0, 'arg1': 5, 'arg2': 65, 'arg3': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
