"""0x480C00 CGameContainer::MarshalMessage, in a made-up world (tools/emu/world.py).

8 sets: five search draws (empty m_lstItems) plus three hand-steered item
walks. The draw sets never enter the item walks, so the hand sets plant
m_lstItems nodes carrying real CItems (GetResRef/GetUsageCount run for real
in the marshal body) and pin m_nPolygon and the area resref so the buffer
assert at 0x480ffc stays inside its bound. items-null plants a NULL CItem*
on n0: both walks skip a NULL entry (count walk 0x480d26, marshal walk
0x480dd4), which is what turns their loop-bottom blocks 0x480d29/0x480e28
into block starts at all — on non-null paths those addresses sit mid-block
and the search's block hook never sees them. The remaining misses are the
operator-new failure arms, assert fail arms, and the multiplayer-only tail.
"""
import world

CASE = world.case(0x480C00, 1372, 'CGameContainer', 'CGameContainer::MarshalMessage', clean=True)

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 22},
    # m_lstItems empty in the draw sets: the count walk at 0x480d13 and the
    # marshal walk at 0x480dc5 both skip their loop-bottom blocks (0x480d29,
    # 0x480e28). One and two planted CItem* nodes walk them; the item the
    # node carries is a real planted CItem, so GetResRef/GetUsageCount run
    # for real in the marshal body.
    'items-1': {'seed': 15, 'set': {'this.m_lstItems.count': 1,
                                    'this.m_lstItems.n0.data.cResRef.name': b'BOW01',
                                    'this.m_lstItems.n0.data.pRes': 0,
                                    'this.m_lstItems.n0.data.m_nAbilities': 3,
                                    'this.m_nPolygon': 0,
                                    'this.m_pArea.m_resRef.name': b'AR0000'}},
    'items-2': {'seed': 15, 'set': {'this.m_lstItems.count': 2,
                                    'this.m_lstItems.n0.data.cResRef.name': b'BOW01',
                                    'this.m_lstItems.n0.data.pRes': 0,
                                    'this.m_lstItems.n0.data.m_nAbilities': 3,
                                    'this.m_lstItems.n1.data.cResRef.name': b'BOW02',
                                    'this.m_lstItems.n1.data.pRes': 0,
                                    'this.m_lstItems.n1.data.m_nAbilities': 3,
                                    'this.m_nPolygon': 0,
                                    'this.m_pArea.m_resRef.name': b'AR0000'}},
    # n0 carries a NULL CItem*: the count walk skips it (0x480d26 je taken ->
    # loop bottom 0x480d29) and the marshal walk continues past it (0x480dd4
    # je taken -> loop condition 0x480e28), marshalling only n1, so cnt ==
    # nItems == 1 and both loop-bottom blocks run.
    'items-null': {'seed': 15, 'set': {'this.m_lstItems.count': 2,
                                       'this.m_lstItems.n0.data': 0,
                                       'this.m_lstItems.n1.data.cResRef.name': b'BOW01',
                                       'this.m_lstItems.n1.data.pRes': 0,
                                       'this.m_lstItems.n1.data.m_nAbilities': 3,
                                       'this.m_nPolygon': 0,
                                       'this.m_pArea.m_resRef.name': b'AR0000'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
