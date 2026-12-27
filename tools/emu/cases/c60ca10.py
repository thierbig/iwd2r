"""0x60CA10 CScreenCreateChar::ResetFeatsPanel, in a made-up world (tools/emu/world.py).

14 sets: the 11 search draws plus three pins; they reach 97 of the 100
basic blocks of the original.
New: 0x60CBBF (spec-unmapped: GetSpecialization 0x12345 matches no
SPECMASK_CLERIC_* arm, so the cleric switch falls through with the column
offset unset), 0x60CE07 and 0x60CE43 (ctrl-null-a/b: arg0.GetControl(0xe)
/ 0xf NULL fire the __LINE__ 3477 / 3484 UTIL_ASSERTs).
Unreached: 0x60ce1c and 0x60ce58 are the add esp,0x10 tails after the
noreturn UtilAssert 0x780C00; 0x60cc2e is the value<=GetFeatValue arm of
the cleric clamp, which needs a nonzero atol — every planted m_tFeats
CString cell is empty, so value is always 0.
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
