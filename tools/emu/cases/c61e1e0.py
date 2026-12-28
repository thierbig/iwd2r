"""0x61E1E0 CUIControlButtonCharGenHairSkinColor::~CUIControlButtonCharGenHairSkinColor, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 16
basic blocks of the original.

dtor-both-null pins this.m_pDecal and this.m_pPalette to 0 so both
je arms fire: 0x61e20c je 0x61e230 (m_pDecal == NULL) and
0x61e238 je 0x61e254 (m_pPalette == NULL) -- the two blocks no
plain seed reaches (every seed starts with both pointers non-NULL,
so those leaders were only ever fallthrough entries that the TB-start
block counter never counts). With both NULL the dtor runs the
tail member destruction only: the 0x13a CString m_delete,
CVidFont::~CVidFont on 0x13e, CVidCell::~CVidCell on 0x52, base
vtable CUIControlBase -- identical call lists both sides.
"""
import world

CASE = world.case(0x61E1E0, 237, 'CUIControlButtonCharGenHairSkinColor', 'CUIControlButtonCharGenHairSkinColor::~CUIControlButtonCharGenHairSkinColor')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pText': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'dtor-both-null': {'seed': 0, 'set': {'this.m_pDecal': 0, 'this.m_pPalette': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
