"""0x621470 CUIControlTextDisplayCharacterScriptScripts::~CUIControlTextDisplayCharacterScriptScripts, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 1 of the 1
basic blocks of the original.
Every block is reached.

Left out: the vtable pointer left in the destroyed object.
"""
import world

CASE = world.case(0x621470, 5, 'CUIControlTextDisplayCharacterScriptScripts', 'CUIControlTextDisplayCharacterScriptScripts::~CUIControlTextDisplayCharacterScriptScripts', skip=('this+0x0',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
