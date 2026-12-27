"""0x63ACA0 CUIControlButtonKeymap::OnLButtonClick, in a made-up world (tools/emu/world.py).

11 sets; they reach 38 of the 43 basic blocks of the original.
New against the search draft: 'screen-null' (chitin.m_pEngineKeymaps NULL ->
the 0x63ACCC assert, EQUAL(assert)), 'popup-13' (m_nSelectedKeymapIndex -1 ->
the CScreenKeymaps::SummonPopup call at 0x63ADF8 and 0x63AE1F).

Still missed, all structural:
- 0x63ACE1, 0x63AE9B: `add esp` dead tails after the noreturn UtilAssert
  0x780C00 calls at 0x63ACDC / 0x63AE96.
- 0x63ADEA + 0x63ADF3: taken only when stubbed CInfGame::sub_5A9830 returns 0
  for the keymap-table word (je at 0x63ADE8); no set makes the stub answer 0.
- 0x63AE86: asserts g_pBaldurChitin->m_pEngineOptions (0x1C78) NULL after the
  0x63AE70 dispatch; pinning 'chitin.m_pEngineOptions': 0 never fired it in a
  case set (reached only by generated draws where the member is never
  materialized), so left out.
"""
import world

CASE = world.case(0x63ACA0, 584, 'CUIControlButtonKeymap', 'CUIControlButtonKeymap::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 3, 'set': {'this.m_pPanel.m_nID': 1}},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 476},
    'draw-6': {'seed': 6},
    'draw-7': {'seed': 10},
    'draw-8': {'seed': 14},
    'screen-null': {'seed': 7, 'set': {'chitin.m_pEngineKeymaps': 0}},
    'popup-13': {'seed': 13, 'set': {'chitin.m_pEngineKeymaps.m_nSelectedKeymapIndex': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
