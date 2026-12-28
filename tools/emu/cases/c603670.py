"""0x603670 CUIControlTextDisplayCharGenPortraits::~CUIControlTextDisplayCharGenPortraits, in a made-up world (tools/emu/world.py).

4 sets reaching 5 of 5 blocks; the free-lane set pins the deleting-dtor
flags arg to 1 so the `test [esp+8],1` arm runs push esi / call operator
delete 0x7fc984 (both sides' real lib_model m_delete stub) / add esp,4 =
blocks 0x60367F + 0x603685 -- the seed draws never drew an odd flags
byte, which is why those two blocks stayed dark before. Body is empty in
both: exe pushes this and calls the base dtor 0x621470, ours calls the
base dtor implicitly.

Left out: the vtable pointer left in the destroyed object.
"""
import world

CASE = world.case(0x603670, 30, 'CUIControlTextDisplayCharGenPortraits', 'CUIControlTextDisplayCharGenPortraits::~CUIControlTextDisplayCharGenPortraits', real=('CUIControlTextDisplayCharacterScriptScripts::~CUIControlTextDisplayCharacterScriptScripts',), skip=('this+0x0',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'free-lane': {'seed': 0, 'arg0': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
