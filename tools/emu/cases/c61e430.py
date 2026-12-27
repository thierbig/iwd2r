"""0x61E430 CUIControlButtonCharGenHairSkinColor::Render, in a made-up world (tools/emu/world.py).

13 sets: the 7 search draws, one per switch arm via this.m_nID pins
(2/3/4/5 select m_colors[6]/[3]/[2]/[1]), one GetShare retry edge
(SHARED then a second loop turn), and one decal-render failure. They
reach 39 of the 44 basic blocks of the original, all EQUAL.

Reached assert heads: default arm (m_nID not in 2..5, our line 14304)
and the m_pDecal->Render bResult assert (our line 14315, fired by
pinning the virtual callee 'CVidCell->Render#0.ret' to 0).

Still missed, by construction:
- 0x61e4b3/0x61e4c7/0x61e4dc: the operator-new NULL arm of the 24-byte
  m_pPalette allocation at 0x61e486 (assert our line 14247). The pin
  vocabulary excludes 'new' stubs, so the allocator cannot be steered.
- 0x61e5ce/0x61e6ed: add esp,0x10 tails behind the noreturn assert
  0x780C00 on the two assert heads above.
"""
import world

CASE = world.case(0x61E430, 730, 'CUIControlButtonCharGenHairSkinColor', 'CUIControlButtonCharGenHairSkinColor::Render')

SETS = {
    'draw-0': {'seed': 23},
    'draw-1': {'seed': 1, 'set': {'this.m_pPalette': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 16},
    'draw-6': {'seed': 18},
    'id2': {'seed': 23, 'set': {
        'this.m_nID': 2,
    }},
    'id4': {'seed': 23, 'set': {
        'this.m_nID': 4,
    }},
    'share-retry': {'seed': 23, 'set': {
        'GetShare#0.ret': 4,
        'GetShare#1.ret': 0,
    }},
    'id3': {'seed': 23, 'set': {
        'this.m_nID': 3,
    }},
    'id5': {'seed': 23, 'set': {
        'this.m_nID': 5,
    }},
    'decal-null': {'seed': 23, 'set': {
        'CVidCell->Render#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
