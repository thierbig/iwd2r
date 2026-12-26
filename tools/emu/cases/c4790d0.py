"""0x4790D0 CGameArea::SetNewResWED(CResWED*) -> void.

Store + inline list walk (exe listing 0x4790d0-0x479101): [this+0x1f8]
m_pResWED = arg; then walk m_lTiledObjects' CPtrList (head
[this+0xa92], node {+0 next, +4 prev, +8 data}) calling
CTiledObject::SetNewResWED 0x54e980 per node with the stored arg.
ours (src/CGameArea.cpp:6453) states the same loop; both images
inline the GetHeadPosition/GetNext walk, so the only call in either
stream is the per-node SetNewResWED.  Nodes are planted VC6-shaped on
both sides (c408660 precedent); the list head is exe-annotated
0xa92 vs ours live (m_lTiledObjects + m_pNodeHead), fold-asserted.
SetNewResWED is stubbed both sides (real body rebinds sprite WEDs);
it is void so only the receiver/arg stream is compared.
"""

import struct
from pathlib import Path

EXE_TILED = 0x54E980           # CTiledObject::SetNewResWED(CResWED*)
EXE_WED_OFF = 0x1F8            # CGameArea::m_pResWED
EXE_HEAD = 0xA92               # m_lTiledObjects.m_pNodeHead

CASE = {
    'name': 'CGameArea::SetNewResWED',
    'short': 'store WED + per-tiled-object SetNewResWED walk',
    'exe': 0x4790D0,
    'ours': 'CGameArea::SetNewResWED',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB60,
    'members': ('m_pResWED', 'm_lTiledObjects'),
    'field_mapped': False,
    'extra': {
        'tiled_orig': EXE_TILED,
        'tiled_ours': ('map', '?SetNewResWED@CTiledObject@@QAEXPAVCResWED@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    head = EXE_HEAD
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head = (layout.our_offsets(pdb, 'CGameArea')
                ['m_lTiledObjects'][0] + 4)   # CPtrList m_pNodeHead
        assert head == EXE_HEAD, hex(head)

    m.add_stub({'name': 'CTiledObject::SetNewResWED', 'kind': 'code',
                'addr': addrs['tiled_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})

    wed = 0 if inp['wed'] is None else blk_alloc(0x20)
    m.set_this(off['m_pResWED'], struct.pack('<I', wed))

    # VC6 CPtrList nodes {+0 next, +4 prev, +8 data}; data = the
    # tiled-object pointer the stub sees as its receiver.
    tiles = [blk_alloc(0x10) for _ in range(inp['ntiles'])]
    chain = tiles + [0]
    for i, tile in enumerate(tiles):
        m.uc.mem_write(tile, struct.pack('<III', chain[i + 1], 0, tile))
    m.uc.mem_write(this + head,
                   struct.pack('<I', tiles[0] if tiles else 0))
    return m


SETS = {
    # empty list: only the m_pResWED store
    'empty': dict(wed=1, ntiles=0),
    # single object gets the WED pointer
    'one': dict(wed=1, ntiles=1),
    # NULL WED still stores and still walks
    'null-wed': dict(wed=None, ntiles=2),
    # three objects: loop tail exercises the jne-back edge
    'three': dict(wed=1, ntiles=3),
}
