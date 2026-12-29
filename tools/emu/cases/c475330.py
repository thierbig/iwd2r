"""0x475330 CGameArea::OnDeactivation, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach all 17
basic blocks of the original.  'mute-already' drives the never-hit skip arm
jne 0x47539c -> 0x47541d (field_1C4A != 0 reads byte_8D2138 = TRUE at
0x475395, so the Get/SetChannelVolume half-mute at 0x4753a6..0x475410 is
skipped and only AddMusicPosition 0x4286B0 runs).
"""
import world

CASE = world.case(0x475330, 272, 'CGameArea', 'CGameArea::OnDeactivation')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'mute-already': {'seed': 9, 'set': {'chitin.field_1C4A': 1,
                                        'static CGameArea::byte_8D2138': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
