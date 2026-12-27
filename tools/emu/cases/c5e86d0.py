"""0x5E86D0 CScreenCharacter::UpdateCharacterStatus, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 20 of the 22
basic blocks of the original.
'dead-no-popup' and 'dead-popup-null-elem' drive the bIsDead loop head
0x5E87A3 and its element test 0x5E87AD (the sprite planted behind
GetDeny's out parameter carries STATE_DEAD in m_derivedStats.m_generalState,
exe [sprite+0x920] bit 0x800).  No set reaches 0x5E87B4 (the
CScreenCharacter::OnCancelButtonClick call) or 0x5E87BB (jump back): with a
non-null popup the cancel loop never terminates in the emulator --
OnCancelButtonClick is stubbed here and its real body is what pops
m_lPopupStack, so the planted stack never shrinks and both sides hit the
instruction cap.
"""
import world

CASE = world.case(0x5E86D0, 269, 'CScreenCharacter', 'CScreenCharacter::UpdateCharacterStatus')

SETS = {
    'draw-0': {'seed': 3, 'set': {'arg0': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3, 'set': {'arg0': 0, 'this.m_lPopupStack.count': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'dead-no-popup': {'seed': 3, 'set': {
        'arg0': 0,
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_derivedStats.m_generalState': 0x800,
        'this.m_lPopupStack.count': 0,
    }},
    'dead-popup-null-elem': {'seed': 3, 'set': {
        'arg0': 0,
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_derivedStats.m_generalState': 0x800,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
