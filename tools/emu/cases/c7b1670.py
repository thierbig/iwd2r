"""emu case 0x7B1670 CVidMosaic::GetTileNumber (ours ?GetTileNumber@CVidMosaic@@QAEHHH@Z).

thiscall int(int x, int y), ret 8 (exe listing 0x7B1670..0x7B16D3).
Exe body: pRes = [this+0xA4] (0x7B1675), m_bDoubleSize = [this+0xB0]
(0x7B167B); nXTiles = WORD [pRes->m_pHeader + 0xC] (m_pHeader at
[pRes+0x50] 0x7B1682, MOSAICHEADER.nXTiles +0xC 0x7B1685); calls
CResMosaic::GetTileSize 0x780370 TWICE (0x7B1689 and 0x7B16B6, both
thiscall with m_bDoubleSize pushed) and divides with idiv: eax =
y/tileSize (0x7B16A2), ebx = that * nXTiles (imul 0x7B16B3), eax =
x/tileSize (0x7B16CA), return eax+ebx (0x7B16CD) = (y/ts)*nXTiles +
x/ts -- signed idiv truncates toward zero, so negative x/y truncate
like C, not floor.  Our src (CVidMosaic.cpp GetTileNumber) computes
the same expression with two pRes->GetTileSize(m_bDoubleSize) calls.

GetTileSize is stubbed under one paired name (exe 0x780370 / ours
?GetTileSize@CResMosaic@@QAEGH@Z), constant ret 64: the record then
carries the m_bDoubleSize argument through on both sides (set2 pushes
1 vs 0 proving the flag reaches the callee identically) and the
divisor stays controlled.  WORD reads zero-extend on both sides
(and ecx,0xffff / and edi,0xffff at 0x7B1696/0x7B169C), so nXTiles
and tileSize are non-negative regardless.

Fixture: this = CVidMosaic (0xB4); [this+0xA4] = pRes block,
[pRes+0x50] = header block, WORD [header+0xC] = 8 (nXTiles).  Exe
offsets are the listing literals above; the ours-side pRes /
m_bDoubleSize / m_pHeader offsets are read live from the PDB
(layout.our_offsets) and asserted against those same exe literals so
drift cannot silently pass (c7b0980 pattern).  MOSAICHEADER is a
shared pinned layout (src/ChDataTypes.h:62: nXTiles WORD at +0xC, same
on both sides), so the fixture blob uses 0xC on both sides.

SETS: set1 x=130 y=130 dbl=0 -> 2*8+2 = 18; set2 same but dbl=1 (flag
arg comparison); set3 x=-130 y=-130 dbl=0 -> idiv truncation pin,
-2*8 + -2 = -18 (floor would give -3*8 + -3 = -27); set4 x=0 y=0 -> 0.
"""

CASE = {
    'name': 'CVidMosaic::GetTileNumber',
    'short': 'CVidMosaic::GetTileNumber',
    'exe': 0x7B1670,
    'ours': ('map', '?GetTileNumber@CVidMosaic@@QAEHHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMosaic',
    'this_size': 0xB4,
    'members': (),          # exe layout can't see pRes through the empty
                            # CResHelper base (c7b0b20 precedent); offsets
                            # below: exe listing literals, ours via PDB
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {'ts_orig': 0x780370,          # CResMosaic::GetTileSize
              'ts_ours': ('map', '?GetTileSize@CResMosaic@@QAEGH@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        # live offsets (never pinned): pRes/m_bDoubleSize on CVidMosaic,
        # m_pHeader on CResMosaic -- asserted against the exe listing
        # literals 0xA4 / 0xB0 / 0x50 so drift fails loudly.
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CVidMosaic')
        mos = layout.our_offsets(pdb, 'CResMosaic')
        o_pres, o_dbl = offs['pRes'][0], offs['m_bDoubleSize'][0]
        o_hdr = mos['m_pHeader'][0]
        assert (o_pres, o_dbl, o_hdr) == (0xA4, 0xB0, 0x50), \
            'layout drift: %s' % ((o_pres, o_dbl, o_hdr),)
    else:
        o_pres, o_dbl, o_hdr = 0xA4, 0xB0, 0x50   # exe listing literals
    nXTILES_OFF = 0xC                  # MOSAICHEADER.nXTiles, shared pinned
    TS = 64                            # constant stub ret both sides
    NX = 8

    BLK_PTR[0] = BLK_LO                # identical fixture addresses both sides
    this = blk_alloc(CASE['this_size'])
    pRes = blk_alloc(0x60)
    hdr = blk_alloc(0x20)
    xa, ya = blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('x', xa, 4, 'val'), ('y', ya, 4, 'val')])
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    m.set_this(o_pres, struct.pack('<I', pRes))
    m.set_this(o_dbl, bytes((inp['dbl'],)))
    m.uc.mem_write(pRes + o_hdr, struct.pack('<I', hdr))
    m.uc.mem_write(hdr + nXTILES_OFF, struct.pack('<H', NX))

    # paired stub: CResMosaic::GetTileSize(BOOL bDemanded), thiscall,
    # pops its 4-byte arg; constant ret keeps the divisor controlled
    # while the record still carries m_bDoubleSize through.
    m.add_stub({'name': 'CResMosaic::GetTileSize', 'kind': 'code',
                'addr': addrs['ts_orig'] if side == 'orig'
                else addrs['ts_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': TS}})
    return m


SETS = {
    'set1-typical': dict(x=130, y=130, dbl=0),   # (130/64)*8 + 130/64 = 18
    'set2-doublesize': dict(x=130, y=130, dbl=1),
    'set3-negative': dict(x=-130, y=-130, dbl=0),  # idiv trunc: -2*8 + -2 = -18
    'set4-zero': dict(x=0, y=0, dbl=0),
}
