"""0x746390 CGameSprite::FaceObject, in a made-up world (tools/emu/world.py).

5 sets; the search found the four draws, reaching 14 of the 17 basic
blocks; null-arg pins the pObject-NULL early return of ACTION_ERROR
(exe 7463b0 mov ax,ds:0x8485ca after test ecx,ecx jne 7463c8);
74643b stays missed = failed-new arm of the inlined CMessageSpriteUpdate
allocation.
"""
import world

CASE = world.case(0x746390, 225, 'CGameSprite', 'CGameSprite::FaceObject')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 5},
    'null-arg': {'seed': 1, 'set': {'arg0': 0}},
    'no-pos': {'seed': 1, 'set': {'this.m_pos.0': -1, 'this.m_pos.4': -1}},  # m_pos == -1,-1 -> guard continues to the m_pArea test (exe 7463e9)
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
