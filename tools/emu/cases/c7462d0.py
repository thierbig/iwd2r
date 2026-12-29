"""0x7462D0 CGameSprite::Face, in a made-up world (tools/emu/world.py).

6 sets: 4 found by the search in that module, plus two hand sets.  The
first pins both m_pos coordinates to -1 (guard 0x7462f4/0x7462fa both
fall through to the m_pArea leg 0x746301).  The second fails the 268-byte
CMessageSpriteUpdate allocation so the new-NULL arm 0x746353 runs.
They reach 13 of the 13 basic blocks of the original.
"""
import world

CASE = world.case(0x7462D0, 182, 'CGameSprite', 'CGameSprite::Face')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 5},
    # m_pos.x == -1 && m_pos.y == -1: both guard jne fall through to the
    # m_pArea test 0x746301 (with m_pArea NULL it returns without a message).
    'pos-both-minus1': {'seed': 1, 'set': {'this.m_pos.0': -1, 'this.m_pos.4': -1, 'this.m_pArea': 0}},
    # operator new returns NULL: xor eax,eax arm 0x746353, still returns -1.
    'new-null': {'seed': 1, 'set': {'new#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
