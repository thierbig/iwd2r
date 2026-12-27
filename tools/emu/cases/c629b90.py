"""0x629B90 CScreenInventory::OnUseButtonClick, in a made-up world (tools/emu/world.py).

7 sets reach 33 of the 39 basic blocks of the original.

Unreached, all structurally dead ends rather than logic:
- 0x629BF1 is the add-esp tail behind the noreturn pGame assert
  (UtilAssert 0x780C00, string 0xE68) at 0x629BDC, reached by pgame-null.
- 0x629C35..0x629C61 is the pItem==NULL fall-through after
  MapButtonIdToItemInfo (0x631130, `test eax,eax` at 0x629C2D): it dismisses
  the requester popup (0x627990) and sets text STRREF 0x27B1 (0x6265E0).
  It needs a button id outside MapButtonIdToItemInfo's switch, but pins to
  the receiver member holding that id ('this.m_nRequesterButtonId', 0x48C)
  did not change the drawn value (tried m_nRequesterButtonId and field_48C),
  so the path stays unsteered.
"""
import world

CASE = world.case(0x629B90, 519, 'CScreenInventory', 'CScreenInventory::OnUseButtonClick')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 131},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 15},
}

# 0x629BDC: the pGame!=NULL assert (0xE68) behind ebx = [g_pBaldurChitin+0x1C54]
# (m_pObjectGame, CBaldurChitin.h:163); the machine stops in the assert.
SETS['pgame-null'] = {'seed': 4, 'set': {'chitin.m_pObjectGame': 0}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
