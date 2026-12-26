"""0x5E0200 CScreenCharacter::UpdateMiscInformation, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 74 of the 90
basic blocks of the original.
No set reaches 0x5E0389, 0x5E03DA (CDimm::ReleaseResObject), 0x5E04A2
(CItem::GetItemType), 0x5E04AB, 0x5E04B5, 0x5E04BA, 0x5E04D2, 0x5E04DC,
0x5E04E4 (CItem::GetGenericName), 0x5E04ED (CBaldurEngine::FetchString),
0x5E04F8, 0x5E051D, 0x5E0524, 0x5E0535 (CBaldurEngine::FetchString) and 2
further blocks.
"""
import world

CASE = world.case(0x5E0200, 1663, 'CScreenCharacter', 'CScreenCharacter::UpdateMiscInformation')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
