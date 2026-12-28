"""0x65D360 CScreenSave::ResetSaveAsPanel, in a made-up world (tools/emu/world.py).

10 sets: 5 found by the search in that module, 5 hand-added; together
they reach 60 of the 64 basic blocks of the original.
The hand sets answer GetControl with NULL: the search always planted a
control there, and the panel walk in CUIPanel::GetControl then always
found one.  button-null answers `arg0.GetControl(0x7)` with 0 so the
non-NULL assert at 0x65D643 (line 0x8bd) fires, edit-null answers
`arg0.GetControl(0x3)` with 0 for the assert at 0x65D6DE (line 0x8ca);
in both the answer is only used after the assert, so nothing dangling.
share-retry answers the first GetShare with SHARED (4), the second with
SUCCESS, so the do-while retry loop head 0x65D3D7 counts and its second
round runs.  findkey-null answers the vtable-slot-1 FindKey on the
GetVariables 0x4286A0 result with NULL, so the 0x65D52C arm sets
m_nChapter = 0.  pgame-null plants chitin.m_pObjectGame = 0 so the
manager-pointer assert at 0x65D38D (line 0x87d) fires on both sides.
Still unreached: 0x65D3A2, 0x65D592, 0x65D658, 0x65D6F3 -- the four
dead `add esp,0x10` tails behind the noreturn UtilAssert 0x780C00.

DISCLOSED draw bound: the SUCCESS block reads
m_gameAreas[m_visibleArea]->m_iPicked, so a drawn m_visibleArea >= 12
(CINFGAME_MAX_AREAS) indexes past the 12-slot array.  Seed 598 draws 35
and both sides then read the same fixture dword 0x00400000 at
[pGame+0x386E] -- but as an id it points at each side's own loaded
image, so [id+0x246] lands on the PE-header page: the original reads
0x44 (file bytes 44 00 00 00 at RVA 0x246 of iwd2.exe), ours reads
0x89740000 (bytes 00 00 74 89 in iwd2r.exe).  That DIFF is a fixture
artifact of an out-of-domain draw, NOT a code difference: both sides'
code is identical here (exe inlines the walk at 0x65D4AD..0x65D4E0,
ours calls GetVisibleArea 0x453040/0x662C00 -- same byte-indexed read),
and pinned m_visibleArea values 0..11 are EQUAL.  The real domain is
[0,12): m_visibleArea holds a CGameArea::m_id slot index (BYTE,
CGameArea.h:255; written at CInfGame.cpp:3066/5192) into the 12-slot
m_gameAreas (CInfGame.h:41,496).  The `range=` below bounds the draw to
that domain, exactly like c46bad0.py bounds its coordinates; it hides
no in-domain difference.
"""
import world

# `range=` models the real domain, not a dodge: m_visibleArea is a slot
# index into m_gameAreas[12] (see docstring for the seed-598 artifact).
CASE = world.case(0x65D360, 1024, 'CScreenSave', 'CScreenSave::ResetSaveAsPanel',
                  range={'chitin\\.m_pObjectGame\\.m_visibleArea$': tuple(range(12))})

SETS = {
    'draw-0': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 3,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'draw-2': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
        'GetShare#0.out2.m_baseStats.m_name': 4294967295,
        'GetChapterText#0.ret': 0,
    }},
    'draw-3': {'seed': 2, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 0,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'button-null': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7)': 0,
    }},
    'edit-null': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3)': 0,
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    # GetShare returns SHARED (4) once: the do-while retry loop at 0x65D3D7
    # takes its back edge, so the loop head counts and the second round runs
    # (SUCCESS=0 on the next call leaves the loop through 0x65D413).
    'share-retry': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 4,
        'GetShare#1.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    # the vtable-slot-1 FindKey on the GetVariables 0x4286A0 result misses
    # CHAPTER_GLOBAL: the NULL arm 0x65D52C sets m_nChapter = 0.
    'findkey-null': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'CVariableHash->FindKey#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    # no game object: the manager-pointer assert at 0x65D38D (line 0x87d)
    # fires on both sides; the assert message is the same text.
    'pgame-null': {'seed': 15, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
