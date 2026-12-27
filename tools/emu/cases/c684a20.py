"""0x684A20 CScreenStore::OpenBag, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 38 of the 44
basic blocks of the original.
All 6 missed blocks are structurally unreachable in the harness:
0x684A6A and 0x684BE7 are operator-new failure arms (je right after
call 0x7FC95B, allocs of 0x130 and 0x14 bytes -- harness allocations
never fail); 0x684A7E/0x684A93 are the pBag!=NULL assert (line 13588)
and its add-esp tail, which fire only when that new returned NULL;
0x684C8D/0x684C9D are the tails after assert 13623 (bag type
[bag+0x8]!=4) whose call site 0x684C88 IS reached and already fires
in 6 of the sets (EQUAL(assert)).
"""
import world

CASE = world.case(0x684A20, 675, 'CScreenStore', 'CScreenStore::OpenBag')

SETS = {
    'draw-0': {'seed': 19, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'DemandResourceFromServer#0.ret': 0,
        'new#0.m_bLocalCopy': 1,
        'new#0.m_pVersion[0]': 83,
        'new#0.m_pVersion[1]': 84,
        'new#0.m_pVersion[2]': 79,
        'new#0.m_pVersion[3]': 82,
        'new#0.m_pVersion[4]': 86,
        'new#0.m_pVersion[5]': 57,
        'new#0.m_pVersion[6]': 46,
        'new#0.m_pVersion[7]': 48,
        'new#0.m_header.m_nType': 1,
        'zz': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'DemandResourceFromServer#0.ret': 0,
        'new#0.m_bLocalCopy': 1,
        'new#0.m_pVersion[0]': 65,
        'new#0.m_pVersion[1]': 84,
        'new#0.m_pVersion[2]': 79,
        'new#0.m_pVersion[3]': 82,
        'new#0.m_pVersion[4]': 86,
        'new#0.m_pVersion[5]': 57,
        'new#0.m_pVersion[6]': 46,
        'new#0.m_pVersion[7]': 48,
        'new#0.m_header.m_nType': 4,
        'zz': 0,
    }},
    'draw-2': {'seed': 0, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'DemandResourceFromServer#0.ret': 0,
        'new#0.m_bLocalCopy': 0,
        'new#0.m_pVersion[0]': 83,
        'new#0.m_pVersion[1]': 84,
        'new#0.m_pVersion[2]': 79,
        'new#0.m_pVersion[3]': 82,
        'new#0.m_pVersion[4]': 65,
        'new#0.m_pVersion[5]': 57,
        'new#0.m_pVersion[6]': 46,
        'new#0.m_pVersion[7]': 65,
        'new#0.m_header.m_nType': 4,
        'zz': 0,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'DemandResourceFromServer#0.ret': 1,
        'new#0.m_bLocalCopy': 0,
        'new#0.m_pVersion[0]': 65,
        'new#0.m_pVersion[1]': 84,
        'new#0.m_pVersion[2]': 79,
        'new#0.m_pVersion[3]': 82,
        'new#0.m_pVersion[4]': 86,
        'new#0.m_pVersion[5]': 57,
        'new#0.m_pVersion[6]': 46,
        'new#0.m_pVersion[7]': 48,
        'new#0.m_header.m_nType': 4,
        'zz': 0,
    }},
    'draw-4': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'chitin.cNetwork.m_bIsHost': 0,
        'DemandResourceFromServer#0.ret': 0,
        'new#0.m_bLocalCopy': 1,
        'new#0.m_pVersion[0]': 83,
        'new#0.m_pVersion[1]': 84,
        'new#0.m_pVersion[2]': 79,
        'new#0.m_pVersion[3]': 82,
        'new#0.m_pVersion[4]': 86,
        'new#0.m_pVersion[5]': 57,
        'new#0.m_pVersion[6]': 46,
        'new#0.m_pVersion[7]': 65,
        'new#0.m_header.m_nType': 4,
        'zz': 0,
    }},
    'draw-5': {'seed': 5, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'DemandResourceFromServer#0.ret': 0,
        'new#0.m_bLocalCopy': 0,
        'new#0.m_pVersion[0]': 83,
        'new#0.m_pVersion[1]': 84,
        'new#0.m_pVersion[2]': 79,
        'new#0.m_pVersion[3]': 82,
        'new#0.m_pVersion[4]': 86,
        'new#0.m_pVersion[5]': 57,
        'new#0.m_pVersion[6]': 46,
        'new#0.m_pVersion[7]': 48,
        'new#0.m_header.m_nType': 1,
        'zz': 0,
    }},
    'draw-6': {'seed': 9, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'DemandResourceFromServer#0.ret': 0,
        'new#0.m_bLocalCopy': 0,
        'new#0.m_pVersion[0]': 83,
        'new#0.m_pVersion[1]': 84,
        'new#0.m_pVersion[2]': 65,
        'new#0.m_pVersion[3]': 82,
        'new#0.m_pVersion[4]': 65,
        'new#0.m_pVersion[5]': 57,
        'new#0.m_pVersion[6]': 46,
        'new#0.m_pVersion[7]': 48,
        'new#0.m_header.m_nType': 4,
        'zz': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
