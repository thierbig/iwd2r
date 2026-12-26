"""0x603690 CUIControlTextDisplayConnectionTCPIPSessions::OnItemSelected, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 12
basic blocks of the original.
No set reaches the assertions at 0x6036A4, 0x6036D9.
"""
import world

CASE = world.case(0x603690, 177, 'CUIControlTextDisplayConnectionTCPIPSessions', 'CUIControlTextDisplayConnectionTCPIPSessions::OnItemSelected')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
