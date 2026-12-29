"""0x5B0020 CInfGame::StepAnimation, in a made-up world (tools/emu/world.py).

13 sets found by the search in that module; draw-13/14 added for row 20 to
drive the case-'4'/'5' scan bodies (1164 of 1189 blocks together). Each scans
one full animation index (~300k instructions) and then assert-terminates:
'SetAnimationType#1.ret': 0 makes index 1's m_animation NULL, so the first
SetSequence after it hits the inline m_animation != NULL assert on both
sides (exe 5b5639 push 0x841 / 5b57f0 for '5'; ours' inlined
CGameAnimation::SetSequence, ObjAnimation.h 2113) and both machines
noreturn-terminate identically instead of blowing the 2M budget. The full
289-index sweep is ~67-104M instructions, so the final exits (5b5768,
5b591b) stay out of reach. Remaining misses are those exits, the other
inline assert arms (0x81a/0x817/0x838 in '4', two arms in '5' -- nothing
nulls m_animation between the calls inside one index, so only the first
wrapper call per index can see NULL) and the dead continuations after the
noreturn UtilAssert calls.
"""
import world

CASE = world.case(0x5B0020, 27395, 'CInfGame', 'CInfGame::StepAnimation', real=('CGameObject::GetPos',), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 1, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 11, 'set': {'arg0': 54, 'GetDeny#0.ret': 4, 'this.m_currAnimation': 1}, 'fix': {}},
    'draw-3': {'seed': 11, 'set': {'arg0': 55}, 'fix': {}},
    'draw-4': {'seed': 11, 'set': {'arg0': 49, 'GetDeny#0.ret': 4, 'this.m_currArmor': 49}, 'fix': {}},
    'draw-5': {'seed': 11, 'set': {
        'arg0': 55,
        'this.m_currAnimation': 288,
        'SetAnimationType#0.ret': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 11, 'set': {'arg0': 54, 'GetDeny#0.ret': 4, 'SetAnimationType#0.ret': 0}, 'fix': {}},
    'draw-7': {'seed': 11, 'set': {'arg0': 55, 'GetDeny#0.out2.m_animation.m_animation': 0}, 'fix': {}},
    'draw-8': {'seed': 11, 'set': {
        'arg0': 54,
        'GetDeny#0.ret': 4,
        'GetDeny#1.out2.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-9': {'seed': 11, 'set': {
        'arg0': 49,
        'GetDeny#0.out2.m_animation.m_animation': 0,
        'this.m_currArmor': 49,
    }, 'fix': {}},
    'draw-10': {'seed': 11, 'set': {'arg0': 49, 'GetDeny#0.ret': 4}, 'fix': {}},
    'draw-11': {'seed': 11, 'set': {
        'arg0': 54,
        'GetDeny#0.ret': 4,
        'this.m_currAnimation': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-12': {'seed': 11, 'set': {
        'GetGroupLeader#0.ret': 7,
        'arg0': 55,
        'GetDeny#0.ret': 4,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # draw-13/14 drive the case-'4' (0x34) and case-'5' (0x35) scan bodies,
    # previously undriven: 0x5B0020 5b55ad..5b5768 and 5b576d..5b591b. Index 0
    # scans one full animation (fits the 2M budget; the full 289-index sweep
    # is ~67-104M instructions). 'SetAnimationType#1.ret': 0 makes index 1's
    # animation NULL so the first SetSequence after it hits the inline
    # m_animation != NULL assert (exe 5b57f0/0x841 for '4'; ours' inlined
    # CGameAnimation::SetSequence, ObjAnimation.h 2113) and both machines
    # noreturn-terminate identically instead of dying on the 2M budget.
    'draw-13': {'seed': 11, 'set': {'arg0': 52, 'GetDeny#0.ret': 4, 'SetAnimationType#1.ret': 0}, 'fix': {}},
    'draw-14': {'seed': 11, 'set': {'arg0': 53, 'GetDeny#0.ret': 4, 'SetAnimationType#1.ret': 0}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
