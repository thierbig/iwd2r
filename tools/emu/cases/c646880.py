"""0x646880 CUIControlButtonMapNoteFlagChoice::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 19 of the 20
basic blocks of the original.
No set reaches 0x6468D0, and none can: it is the 'xor ecx,ecx' behind
'jge 0x6468D9' (0x6468CE), which tests ecx = nSequence & 0xFF, always
0..255. It is the dead '< 0' side of min(BYTE, 7).
"""
import world

CASE = world.case(0x646880, 190, 'CUIControlButtonMapNoteFlagChoice', 'CUIControlButtonMapNoteFlagChoice::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 161},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
