"""0x702900 CGameSprite::VerbalConstant, in a made-up world (tools/emu/world.py).

12 sets: the 9 found by the search in that module, plus 3 hand-steered
sets that turn the talk-table fetch into a real STR_RES (structs=True)
with a pinned subtitle line that survives (GetCustomSound returns
nonzero and FindKey misses, so the custom-sound branch that would
overwrite szText with "" stays out). One loads a PC whose fetched sound
is unloaded (seed 7 draws m_pRes == 0; GetRes() == NULL forces show),
one loads a PC with the sound loaded (seed 6 draws m_pRes, the
request-flag and the resref nonzero: the CancelRequest chain runs, Play
succeeds and GetPlayTime 40000/66 >= 600 so the 300-frame cap applies),
one is not a PC and shows the NPC subtitle arm. They reach 93 of the 98
basic blocks of the original; 702afc/702b22/702b28/702b43/702b5a stay
out of reach because entering them needs m_secondarySounds to trim to
"" together with the custom-sound name, and the world cannot pin a
member CString's characters.

A corpus seed (480, not part of these sets) shows one DIFF: the NPC
DisplayText's color argument reads 0x3 in the original vs 0x0 in ours.
Investigated and left alone: both sides compute the color as
RANGE_COLORS[byte at this+0x5CA] over byte-identical 115-entry tables
(0x7029f2-0x702a0e vs our CGameSprite.cpp nameColor line), but the
original then reloads its push register from the recycled sText stack
slot (702bda mov ebx,[esp+0x20], while the color is saved once at
[esp+0x24] and never reloaded), so the value it passes under stub-world
emulation is stack-slot filler, not the computed color (pins on the
m_colors dword do not move it; 0x3 exists only past the table's end).
Reading a dead stack slot is UB-shaped; we do not copy it.
"""
import world

CASE = world.case(0x702900, 1363, 'CGameSprite', 'CGameSprite::VerbalConstant',
                  clean=True, structs=True)

SET_TEXT = {                      # a fetched STR_RES with a real subtitle line
    'Fetch#0.out2.szText': b'HELLO OVER HERE',
    'GetCustomSound#0.ret': 1,    # nonzero: FindKey is consulted...
    'FindKey#0.ret': 0,           # ...and misses, so the custom branch that
                                  # would overwrite szText with "" stays out
    'GetCustomSound#0.out1': b'  snd  ',
}

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 9, 'set': {'this.m_typeAI.m_nEnemyAlly': 2}},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 6, 'set': {'GetResObject#0.ret': 0}},
    'draw-4': {'seed': 292},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 6, 'set': {'this.m_typeAI.m_nEnemyAlly': 2}},
    'draw-7': {'seed': 30},
    'draw-8': {'seed': 37},
    # PC, fetched sound unloaded (seed 7 draws m_pRes == 0): GetRes() == NULL
    # forces show, so the subtitle arm runs with the pinned text.
    'pc-null-text': {'seed': 7, 'set': dict(SET_TEXT, **{
        'this.m_typeAI.m_nEnemyAlly': 2})},
    # PC with the fetched sound loaded (seed 6 draws m_pRes, the request
    # flag and the resref nonzero): the CancelRequest chain runs, Play
    # succeeds, 40000/66 >= 600 caps the counter, subtitles pinned on.
    'pc-loaded-cap': {'seed': 6, 'set': dict(SET_TEXT, **{
        'this.m_typeAI.m_nEnemyAlly': 2,
        'chitin.m_pObjectGame.m_cOptions.m_bSubtitles': 1,
        'Play#0.ret': 1,
        'GetPlayTime#0.ret': 40000})},
    # Same fetch, not a PC: the NPC play branch displays the text too.
    'npc-text': {'seed': 1, 'set': dict(SET_TEXT, **{
        'this.m_typeAI.m_nEnemyAlly': 0})},
}

def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
