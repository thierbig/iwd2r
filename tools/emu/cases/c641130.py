"""0x641130 CScreenMap::OnPortraitLDblClick, in a made-up world (tools/emu/world.py).

6 sets; they reach 17 of the 18 basic blocks of the original.
'assert-nopanel': GetPanel(2) == NULL -> the "panel != NULL" assert (641146).
'center-view': plants the panel, the map control and one CArea shared by
mc.m_pArea and s0.m_pArea, so pSprite->GetArea() == pMapControl->m_pArea holds and
the CenterViewPort arm runs (6411e6..641237: both GetPos virtuals + the
CenterViewPort call with pt (0, -1) on both sides).
0x64115B: dead add esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x641130, 311, 'CScreenMap', 'CScreenMap::OnPortraitLDblClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'assert-nopanel': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2)': 0}},
    'center-view': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x2)': '&pn:CUIPanel',
        'pn.GetControl(0x2)': '&mc:CUIControlButtonMapAreaMap',
        'mc.m_pArea': '&a0:CArea',
        'GetShare#0.out2': '&s0:CGameSprite',
        'GetShare#1.out2': '&s0:CGameSprite',
        's0.m_pArea': '&a0:CArea',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
