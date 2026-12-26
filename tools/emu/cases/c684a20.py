"""0x684A20 CScreenStore::OpenBag, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 44
basic blocks of the original.
No set reaches the assertion at 0x684A7E. No set reaches 0x684A6A, 0x684B6A,
0x684B71, 0x684B86 (CResRef::GetResRefStr), 0x684B92 (CResRef::CResRef),
0x684BA9 (CResRef::CResRef), 0x684BCE (CResRef::operator=), 0x684BE5, 0x684BE7,
0x684BE9, 0x684BF8, 0x684C01 (CMessageHandler::AddMessage), 0x684C15, 0x684C8D
and 1 further blocks.
"""
import world

CASE = world.case(0x684A20, 675, 'CScreenStore', 'CScreenStore::OpenBag')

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
    'draw-2': {'seed': 5, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 19, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-5': {'seed': 26, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
