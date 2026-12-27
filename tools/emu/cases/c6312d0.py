"""0x6312D0 CScreenInventory::SwapWithWeaponSet, in a made-up world (tools/emu/world.py).

9 sets; they reach 43 of the 47 basic blocks of the original.
The weapon set keeps to 0..3, the four buttons there are.
The pinned-NULL sets reach the panel/button assertions at 0x63141C
(GetPanel(2), assert 0x23E1), 0x631447 (GetControl(0x6d), assert 0x23E7)
and 0x63149D (GetControl(0x65), assert 0x23F3); the remaining misses
0x6312F7/0x631431/0x63145C/0x6314B2 are dead add-esp tails after the
noreturn assert call.
"""
import world

CASE = world.case(0x6312D0, 535, 'CScreenInventory', 'CScreenInventory::SwapWithWeaponSet')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 2}},
    'draw-1': {'seed': 5, 'set': {'arg0': 2}},
    'draw-2': {'seed': 1, 'set': {'arg0': 2}},
    'draw-3': {'seed': 5, 'set': {'arg0': 2, 'GetShare#0.out2.m_equipment.m_items[42]': 0}},
    'draw-4': {'seed': 7, 'set': {'arg0': 2}},
    'draw-5': {'seed': 8, 'set': {'arg0': 0}},
    'panel-null': {'seed': 0, 'set': {'arg0': 2, 'this+0x30.GetPanel(0x2)': 0}},
    'ctrl-6d-null': {'seed': 0, 'set': {
        'arg0': 2, 'this+0x30.GetPanel(0x2).GetControl(0x6d)': 0}},
    'ctrl-65-null': {'seed': 0, 'set': {
        'arg0': 2, 'this+0x30.GetPanel(0x2).GetControl(0x65)': 0}},
    'arg0-4': {'seed': 0, 'set': {'arg0': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
