"""0x603670 CUIControlTextDisplayCharGenPortraits::~CUIControlTextDisplayCharGenPortraits, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.
No set reaches 0x60367F, 0x603685.

Left out: the vtable pointer left in the destroyed object.
"""
import world

CASE = world.case(0x603670, 30, 'CUIControlTextDisplayCharGenPortraits', 'CUIControlTextDisplayCharGenPortraits::~CUIControlTextDisplayCharGenPortraits', real=('CUIControlTextDisplayCharacterScriptScripts::~CUIControlTextDisplayCharacterScriptScripts',), skip=('this+0x0',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
