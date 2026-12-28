"""0x606D00 CScreenCreateChar::~CScreenCreateChar, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 47 of the 48
basic blocks of the original.
null-members pins the NULL arms of every deleted member: m_animation (je
0x606d36 -> 0x606d48), m_tSkinColor.m_pNamesX (je 0x606dbc -> 0x606ddb) and
m_tHairColor.m_pNamesX (je 0x606e24 -> 0x606e43).  The two CResHelper<>
template-base pointers have no declaration leaves(), so they are pinned by
object offset through the set's 'fix' dict (0x14E + 0x10 and 0x172 + 0x10,
the dwords the exe tests at 0x606db6/0x606e1e).
0x606DA1 is dead: the dtor stores 0 to m_animation.m_animation at 0x606d3e
whenever the entry value was non-NULL and it is 0 at entry otherwise, so the
re-read at 0x606d88 is always NULL (je 0x606d9f taken; the stubbed Release
cannot write it back).
"""
import world

CASE = world.case(0x606D00, 589, 'CScreenCreateChar', 'CScreenCreateChar::~CScreenCreateChar')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-members': {'seed': 0, 'fix': {
        # m_pNamesX of the two C2DArrays: the CResHelper<> template base has no
        # declaration leaves(), so its cells are addressed by object offset
        # (0x14E + 0x10 and 0x172 + 0x10, the dwords the exe tests at
        # 0x606db6/0x606e1e); typed so the NULL pins below bind
        'this.0x15e': 'void*', 'this.0x182': 'void*',
    }, 'set': {
        'this.m_animation.m_animation': 0,
        'this.0x15e': 0,
        'this.0x182': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
