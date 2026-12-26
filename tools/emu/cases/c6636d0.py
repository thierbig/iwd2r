"""0x6636D0 CScreenSinglePlayer::OnModifyButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 20
basic blocks of the original.
No set reaches the assertion at 0x6636FB. No set reaches 0x6637F0
(CBaldurMessage::SendArbitrationLockRequestToServer), 0x6637FD.

Left out: the arbitration request of a network game (not in ours).
"""
import world

CASE = world.case(0x6636D0, 318, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnModifyButtonClick')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
