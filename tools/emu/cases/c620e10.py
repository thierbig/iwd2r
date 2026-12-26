"""0x620E10 CUIControlButtonCharGenMemorizedDivineSpellSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 69
basic blocks of the original.
No set reaches the assertions at 0x620F7C, 0x620FA1, 0x620FFB. No set reaches
0x620E46 (CGameObjectArray::GetDeny), 0x620FF3, 0x621013 (CResRef::operator=),
0x62103F (CResRef::operator!=), 0x62104D, 0x621051, 0x62106A, 0x621084
(CSpell::Demand), 0x621095 (CSpell::GetDescription), 0x62109E
(CSpell::Release), 0x6210AB, 0x6210BB, 0x6210CB, 0x6210D1
(CGameSprite::RemoveDomainSpell) and 18 further blocks.

Left out: the arrays made and freed for the copies of the spell lists.
"""
import world

CASE = world.case(0x620E10, 1206, 'CUIControlButtonCharGenMemorizedDivineSpellSelection', 'CUIControlButtonCharGenMemorizedDivineSpellSelection::OnLButtonClick', skip=('m_new', 'm_delete'))

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
