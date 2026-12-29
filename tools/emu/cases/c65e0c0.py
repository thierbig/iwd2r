"""0x65E0C0 CScreenSave::CancelEngine, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach all 6 basic
blocks of the original (0x65E0C3 and 0x65E0DB are the loop head and the
loop-body block: only a second pass through the loop makes them count).
'loop' is that second pass: two popups (tail ids 3 then 2), all three
panels in m_cUIManager.m_lPanels, m_bInitialized set.  The first
OnCancelButtonClick pops id 3 and returns, the loop-back jmp re-enters
the head, the second pops id 2 and EnableMainPanel plays GAM_04 before
UpdateMainPanel returns; both sides run EQUAL end to end (the --one
trace shows GAM_03 then GAM_04 on each).
That needed CBaldurEngine::PlayGUISound stubbed (0x4281B0 exe, ours by
map symbol): the real body runs a CSound whose sound-manager vtable is
junk in the made-up world and both sides die wild.  It is a depth-3
callee -- EnableMainPanel and the inlined ShowPopupPanel call it --
beyond the depth callees() descends, so the case carries it in
CASE['add_stubs'] (a world.py addition, disclosed in the task report);
the stub records the 8 pointed-to CResRef bytes, so a wrong or
reordered sound constant still shows as a DIFF.
"""
import world

CASE = world.case(0x65E0C0, 31, 'CScreenSave', 'CScreenSave::CancelEngine', real=('CScreenSave::OnCancelButtonClick', 'CScreenSave::DismissPopup'),
                  add_stubs=({'name': 'CBaldurEngine::PlayGUISound', 'exe': 0x4281B0,
                              'ours_map': '?PlayGUISound@CBaldurEngine@@QAEXABVCResRef@@@Z',
                              'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                              'action': lambda m, raw: (0, ['resref:' + bytes(m.uc.mem_read(raw[1], 8)).hex()])},))

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 2,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 2,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 3,
    }},
    'draw-2': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 1,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 2,
    }},
    'draw-3': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 3,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 2,
    }},
    'loop': {'seed': 1, 'set': {
        'arg0': 5,
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel',
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel',
        'p0.m_nID': 2,
        'p1.m_nID': 3,
        'this.m_cUIManager.m_pFocusedControl': 0,
        'this.m_cUIManager.m_bInitialized': 1,
        'this.m_cUIManager.m_lPanels.count': 3,
        'this.m_cUIManager.m_lPanels.n0.data': '&p0:CUIPanel',
        'this.m_cUIManager.m_lPanels.n1.data': '&p1:CUIPanel',
        'this.m_cUIManager.m_lPanels.n2.data': '&p2:CUIPanel',
        'p2.m_nID': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
