"""0x6A02A0 CScreenWorldMap::SetChatEditBoxStatus, in a made-up world (tools/emu/world.py).

4 sets; they reach 9 of the 10 basic blocks of the original.
'edit-null' makes m_pMainPanel->GetControl(7) return NULL so the
pEdit != NULL assertion at 0x6A02BE (line 4480) fires on both sides.
The one block still missed is the dead `add esp,0x10` tail 0x6A02D3
behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x6A02A0, 109, 'CScreenWorldMap', 'CScreenWorldMap::SetChatEditBoxStatus')

SETS = {
    'draw-0': {'seed': 71, 'set': {'arg1': 1}},
    'draw-1': {'seed': 71, 'set': {'arg1': 1, 'this.m_pMainPanel': None}},
    'draw-2': {'seed': 71, 'set': {'arg1': 1, 'this.m_pMainPanel.m_nID': 3}},
    'edit-null': {'seed': 71, 'set': {
        'arg1': 1,
        'this.m_pMainPanel.m_nID': 3,
        'this.m_pMainPanel.GetControl(0x7)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
