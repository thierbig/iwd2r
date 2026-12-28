"""0x667D10 CUIControlScrollBarSinglePlayerParties::InvalidateItems, in a made-up world (tools/emu/world.py).

10 sets: the first 6 were found by the search in that module, the other 4
were written by hand. They reach 21 of the 23 basic blocks of the original.

The original: pSinglePlayer = g_pBaldurChitin->m_pEngineSinglePlayer,
asserted not NULL (line 5469, 0x667D3B); a CSingleLock on the manager's
critical section (0x667D5D..0x667D6C); m_nTopParty clamped to
max(min(m_nTopParty, m_nPartyCount - 6), 0) (signed, 0x667D94..0x667DA9);
then CScreenSinglePlayer::UpdatePopupPanel is INLINED as a switch on the
panel id (jump table 0x667E1C): 3 calls UpdateModifyCharacterPanel
(0x6627C0), 10 calls UpdatePartySelectionPanel (0x664010), 5, 6, 7 and 8
do nothing, anything else asserts FALSE (line 1195, 0x667DD6); then the
lock is released twice (Unlock, then the destructor's Unlock).
Ours keeps UpdatePopupPanel as a call (NOTE: Uninline): the world runs it
for real, so the same two callees are compared.

The hand sets:
  no-screen  chitin.m_pEngineSinglePlayer = NULL -> the assert (0x667D3B)
  id10       panel id 10 -> UpdatePartySelectionPanel (0x667DCD)
  id5        panel id 5  -> nothing between the locks (0x667DEF)
  id9        panel id 9  -> assert FALSE (0x667DD6)

Not tested: 0x667D50 and 0x667DEC, the dead 'add esp, 0x10' tails behind
the two assertions (UtilAssert does not return). The lock is a known
deviation (ours: compat CSingleLock), not compared call for call.
"""
import world

CASE = world.case(0x667D10, 266, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::InvalidateItems')

SETS = {
    'draw-0': {'seed': 110},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0, 'set': {'this.m_pPanel.m_nID': 3}},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer.m_nPartyCount': 3, 'this.m_pPanel.m_nID': 3}},
    'draw-5': {'seed': 1, 'set': {
        'chitin.m_pEngineSinglePlayer.m_nTopParty': 4,
        'chitin.m_pEngineSinglePlayer.m_nPartyCount': 53,
        'this.m_pPanel.m_nID': 3,
    }},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
    'id10': {'seed': 0, 'set': {'this.m_pPanel.m_nID': 10}},
    'id5': {'seed': 0, 'set': {'this.m_pPanel.m_nID': 5}},
    'id9': {'seed': 0, 'set': {'this.m_pPanel.m_nID': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
