"""0x401190 CResWED::GetLayerHeader(UINT nLayer), differential emu.

15 bytes, thiscall, ret 4.  Exe (0x401190 listing): !m_bParsed
([ecx+0x68], 0x401190-99) -> NULL; m_pHeader = [ecx+0x50], nLayer
([esp+4]) unsigned >= [hdr+8] nLayers (0x40119f-a6, jb) -> NULL;
return m_pLayers ([ecx+0x54]) + nLayer*0x18 (0x4011ad-b6: lea
eax,[eax+eax*2]; lea eax,[ecx+eax*8]) -- sizeof(WED_LAYERHEADER) =
0x18.  Ours (src/CResWED.cpp GetLayerHeader) is the same two guards
and the same &m_pLayers[nLayer]; ours' WED_LAYERHEADER sits at the
exe's frozen offsets (BalDataTypes.h), so the shared-shaped fixture
of c4011c0 serves both sides.

Fixture: this = zeroed 0x6C block; header block (nLayers at +8),
two layer entries (stride 0x18, no payload planted -- the return is
the computed pointer itself and both sides run on identical block
addresses, BLK_PTR reset).  No calls.  Sets: mid-grid hit, origin,
unparsed, layer OOB (== nLayers), layer at the last valid index,
huge layer index.
"""

import struct

CASE = {
    'name': 'CResWED::GetLayerHeader',
    'short': 'ResWED::GetLayerHeader',
    'exe': 0x401190,
    'ours': ('map', '?GetLayerHeader@CResWED@@QAEPAUWED_LayerHeader_st@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6C,
    'members': ('m_bParsed', 'm_pHeader', 'm_pLayers'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

NLAYERS = 2


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    header = blk_alloc(0x2C)
    layers = blk_alloc(NLAYERS * 0x18)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nLayer', blk_alloc(4), 4, 'val')])
    m.set_arg('nLayer', 0, struct.pack('<I', inp['layer'] & 0xFFFFFFFF))

    m.uc.mem_write(header + 8, struct.pack('<I', inp['nlayers']))
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + off['m_pHeader'], struct.pack('<I', header))
    m.uc.mem_write(this + off['m_pLayers'], struct.pack('<I', layers))
    return m


def S():
    return dict(parsed=1, nlayers=NLAYERS)


SETS = {
    # hit: &layers[1] = layers + 0x18
    'glh-mid': dict(S(), layer=1),
    # origin: layers + 0
    'glh-origin': dict(S(), layer=0),
    # last valid layer
    'glh-last': dict(S(), layer=NLAYERS - 1),
    # unparsed: NULL before any deref
    'glh-unparsed': dict(S(), parsed=0, layer=0),
    # layer == nLayers (exclusive bound) -> NULL
    'glh-layer-oob': dict(S(), layer=NLAYERS),
    # huge layer index -> NULL
    'glh-layer-huge': dict(S(), layer=0x40000000),
}
