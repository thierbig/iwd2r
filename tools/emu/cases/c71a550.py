"""0x71A550 CGameSprite::sub_71A550, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 53 of the 53
basic blocks of the original. use-5 pins m_abilityId.m_itemType = 5 to
drive the whole FireSpell arm (exe 71a6ea..71a739: inline SetLastTarget
triple, out-of-line SetLastTarget 0x71ab80, FireSpell 0x467c50, then
`jmp 71ab3c` straight to the epilogue - NO AddAction, NO m_interrupt,
unlike the 3/4 arms which share the `call [edx+0x74]` + [esi+0x470]=1
tail at 71ab26).
"""
import world

CASE = world.case(0x71A550, 1579, 'CGameSprite', 'CGameSprite::sub_71A550', real=('CInfGame::SetLastTarget',), clean=True)

SETS = {
    'draw-0': {'seed': 28},
    'draw-1': {'seed': 7, 'set': {'this.m_currentUseButton.m_abilityId.m_itemType': 4}},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'use-5': {'seed': 7, 'set': {'this.m_currentUseButton.m_abilityId.m_itemType': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
