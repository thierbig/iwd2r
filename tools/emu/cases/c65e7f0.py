"""0x65E7F0 CUIControlButtonSaveCancel::OnLButtonClick, in a made-up world (tools/emu/world.py).

The original inlines CScreenSave::OnMainCancelButtonClick AND the body of
CScreenSave::StopSave: switch on m_nEngineState ([this+0x45c] via table
0x65e8a4, default asserts at 0x65e83f, line 1055), SelectEngine
(vtbl+0x2c, g_pBaldurChitin->m_pEngineOptions [eax+0x1c78]), pGame->field_50D8
= 0, call FreeGameSlots 0x65ba80 out-of-line, then m_aGameSlots.SetSize(0, -1)
(CPtrArray 0x7fbc5f, this = pSave+0x460) and the body of KillCapture unrolled
(pCtrl = [pSave+0x44] = m_cUIManager.m_pFocusedControl; vcall [vtbl+0xc] =
KillFocus; NULL store).  Ours keeps OnMainCancelButtonClick, StopSave and
KillCapture out-of-line with the same statements in the same order.

7 sets: 4 draws, the pSave-NULL assert 0x65e800, the state-4 default assert
0x65e83f, and a planted focused control driving the KillFocus vcall arm
0x65e891..0x65e896.
"""
import world

CASE = world.case(0x65E7F0, 177, 'CUIControlButtonSaveCancel', 'CUIControlButtonSaveCancel::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
    'no-save': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
    'state-4': {'seed': 0, 'set': {'chitin.m_pEngineSave.m_nEngineState': 4}},
    'capture': {'seed': 0, 'set': {
        'chitin.m_pEngineSave.m_cUIManager.m_pFocusedControl': '&ctl:CUIControlBase'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
