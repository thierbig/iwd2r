"""0x77B850 CUIControlButtonContractDialogChatMedium::OnLButtonUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 31 of the 31
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77B850, 431, 'CUIControlButtonContractDialogChatMedium', 'CUIControlButtonContractDialogChatMedium::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 1, 'set': {'SetActive#0.ret': 1}},
    'draw-2': {'seed': 1, 'set': {
        'CUIControlButtonContractDialogChatMedium->InvalidateRect#0.ret': 11,
        'this.m_bActive': 1,
        'FrameSet#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
