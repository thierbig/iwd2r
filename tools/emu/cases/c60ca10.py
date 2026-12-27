"""0x60CA10 CScreenCreateChar::ResetFeatsPanel, in a made-up world (tools/emu/world.py).

14 sets: the 11 search draws plus three pins; they reach 99 of the 100
basic blocks of the original.
New: 0x60CBBF (spec-unmapped: GetSpecialization 0x12345 matches no
SPECMASK_CLERIC_* arm, so the cleric switch falls through with the column
offset unset), 0x60CE07 and 0x60CE43 (ctrl-null-a/b: arg0.GetControl(0xe)
/ 0xf NULL fire the __LINE__ 3477 / 3484 UTIL_ASSERTs), 0x60CC2E and
0x60CCD1 (atol-cell: both feat clamps' SetFeatValue blocks).
New: 0x60CC2E and 0x60CCD1 (atol-cell: the shared SetFeatValue blocks of
the cleric and race clamps — see below).
Unreached: 0x60ce1c and 0x60ce58 are the add esp,0x10 tails after the
noreturn UtilAssert 0x780C00 (line 3492/3499 feat-range asserts) — dead
behind the assert on both sides.
"""
import world

CASE = world.case(0x60CA10, 1182, 'CScreenCreateChar', 'CScreenCreateChar::ResetFeatsPanel', real=('CGameSprite::GetFeatValue', 'CGameSprite::SetFeatValue', 'CRuleTables::GetFeatId'))

SETS = {
    'draw-0': {'seed': 21, 'set': {
        'arg1.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 131072,
        'chitin.m_pObjectGame.m_ruleTables.m_tFeats.m_nSizeY': 1,
    }},
    'draw-1': {'seed': 16, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 1048576}},
    'draw-2': {'seed': 4, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 65536}},
    'draw-3': {'seed': 0, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 32768}},
    'draw-4': {'seed': 2, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 262144}},
    'draw-5': {'seed': 11, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 2097152}},
    'draw-6': {'seed': 3, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 4194304}},
    'draw-7': {'seed': 5, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 524288}},
    'draw-8': {'seed': 45, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 8388608}},
    'draw-9': {'seed': 6, 'set': {'arg1.m_startTypeAI.m_nClass': 1, 'GetSpecialization#0.ret': 65536}},
    'draw-10': {'seed': 19, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 1048576}},
}

# The cleric loop's specialization switch (src/CScreenCreateChar.cpp:2397)
# maps the 9 SPECMASK_CLERIC_* values to a column offset; any other
# GetSpecialization value falls through to 0x60CBBF (offset stays unset).
SETS['spec-unmapped'] = {'seed': 0, 'set': {
    'arg1.m_startTypeAI.m_nClass': 3,
    'GetSpecialization#0.ret': 0x12345,
}}
# 0x60CC2E and 0x60CCD1 (the shared SetFeatValue blocks of the cleric and
# race clamps): both read m_tFeats at (x, y), atol the CString and set the
# feat when value > GetFeatValue.  With m_nSizeX 1 every x (class+2 = 5,
# column+14 >= 14, race column+23 >= 23) is out of bounds, so all three
# loops fall into the fallback CString m_default; pin it to b'9' so every
# read atol's to 9 > any current feat value (the 0x75c bitfield reads 0/1)
# and each clamp calls SetFeatValue on both sides (probe: arg1+0x75c
# fd -> 7dfd, six feat bits set; the draw-0 sets keep their atol = 0 path).
SETS['atol-cell'] = {'seed': 21, 'set': {
    **SETS['draw-0']['set'],
    'chitin.m_pObjectGame.m_ruleTables.m_tFeats.m_nSizeX': 1,
    'chitin.m_pObjectGame.m_ruleTables.m_tFeats.m_default': b'9',
}}
# 0x60CE07 (assert __LINE__ 3477): pPanel->GetControl(14) NULL in the first
# button-loop iteration (nButtonId 15).
SETS['ctrl-null-a'] = {'seed': 21, 'set': {
    **SETS['draw-0']['set'],
    'arg0.GetControl(0xe)': 0,
}}
# 0x60CE43 (assert __LINE__ 3484): GetControl(15) NULL while GetControl(14)
# returned a control, so the first assert passes.
SETS['ctrl-null-b'] = {'seed': 21, 'set': {
    **SETS['draw-0']['set'],
    'arg0.GetControl(0xf)': 0,
}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
