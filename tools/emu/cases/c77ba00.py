"""0x77BA00 CUIControlButtonExpandDialogChatSmall::OnLButtonUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 39 of the 39
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77BA00, 596, 'CUIControlButtonExpandDialogChatSmall', 'CUIControlButtonExpandDialogChatSmall::OnLButtonUp', real=('CUIControlButtonSinglePlayerPortrait::SetPortrait',))

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetPanel_21_0#0.ret': 0}},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 33},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
