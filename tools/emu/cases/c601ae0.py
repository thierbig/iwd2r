"""0x601AE0 CScreenConnection::AutoStartDirectPlayLobby, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 22
basic blocks of the original.
No set reaches 0x601B79, 0x601B86, 0x601B95 (CScreenConnection::SummonPopup),
0x601BB2, 0x601BBB (CInfGame::sub_59FA00), 0x601BD9
(CMultiplayerSettings::InitializeSettings), 0x601BEF
(CMultiplayerSettings::SetPlayerReady), 0x601C28, 0x601C33
(CScreenConnection::DismissPopup), 0x601C3A, 0x601C43 (CInfGame::NewGame),
0x601C57, 0x601C6E, 0x601C82 and 1 further blocks.

Left out: starting a network game (the direct play parts are not in ours).
"""
import world

CASE = world.case(0x601AE0, 464, 'CScreenConnection', 'CScreenConnection::AutoStartDirectPlayLobby')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
