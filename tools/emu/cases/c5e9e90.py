"""0x5E9E90 CScreenCharacter::OnPlayButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 73 of the 88
basic blocks of the original.
No set reaches 0x5E9F17 (CGameObjectArray::GetDeny), 0x5E9FEE, 0x5EA02B
(CInfGame::GetDirSounds), 0x5EA1AA, 0x5EA1BB, 0x5EA1C9, 0x5EA1D2, 0x5EA1E5,
0x5EA1F7, 0x5EA207, 0x5EA220, 0x5EA232, 0x5EA242, 0x5EA375 (CSound::Play) and 1
further blocks.
"""
import world

CASE = world.case(0x5E9E90, 1509, 'CScreenCharacter', 'CScreenCharacter::OnPlayButtonClick')

SETS = {
    'draw-0': {'seed': 10, 'set': {'GetShare#0.ret': 0}},
    'draw-1': {'seed': 1, 'set': {'GetShare#0.ret': 0}},
    'draw-2': {'seed': 2, 'set': {'GetShare#0.ret': 0}},
    'draw-3': {'seed': 15, 'set': {'GetShare#0.ret': 0}},
    'draw-4': {'seed': 19, 'set': {'GetShare#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
