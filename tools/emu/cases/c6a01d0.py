"""0x6A01D0 CScreenWorldMap::GetChatEditBoxStatus, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
'edit-null' makes m_pMainPanel->GetControl(7) return NULL so the
pEdit != NULL assertion at 0x6A0203 (line 4442) fires on both sides.
The last unreached block is the dead add esp,0x10 tail 0x6A0218
behind the noreturn UtilAssert 0x780C00, undrivable by design.
"""
import world

CASE = world.case(0x6A01D0, 199, 'CScreenWorldMap', 'CScreenWorldMap::GetChatEditBoxStatus')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pMainPanel.m_nID': 3}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {
        'this.m_pMainPanel.m_nID': 3,
        'this.m_pMainPanel': None,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-3': {'seed': 0, 'set': {
        'this.m_pMainPanel.m_nID': 3,
        'this.m_pMainPanel': None,
        'CUIControlEdit->GetText#0.ret': 0,
    }},
    'edit-null': {'seed': 0, 'set': {
        'this.m_pMainPanel.m_nID': 3,
        'this.m_pMainPanel.GetControl(0x7)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
