"""0x675380 CScreenStore::UpdateIdentifyPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 66 of the 99
basic blocks of the original.
No set reaches the assertions at 0x67540E, 0x675430, 0x6755FC, 0x675817,
0x67583E, 0x675864, 0x6758C8. No set reaches 0x675653 (CItem::operator==),
0x675661, 0x675665 (CItem::SetResRef), 0x675676, 0x6756A7, 0x6756CD
(CItem::GetGenericName), 0x6756D2 (CBaldurEngine::FetchString), 0x6756DD,
0x6756F7, 0x675708, 0x675724, 0x67572B, 0x67573F, 0x67575D and 5 further
blocks.
"""
import world

CASE = world.case(0x675380, 1472, 'CScreenStore', 'CScreenStore::UpdateIdentifyPanel')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 4, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
