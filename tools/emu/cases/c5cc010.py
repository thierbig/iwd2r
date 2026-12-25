"""0x5CC010 CVRamPool::InvalidateAll.

thiscall, void, no stack args (plain ret).  Loop over m_nVTiles ([this+0],
re-read at the loop tail 0x5cc038): defs = [this+8] (m_pTileDefs, 12-byte
TileDefinition stride, esi += 0xC at 0x5cc03b); when defs[i].pTileSet
(defs+esi+8, 0x5cc01f) is non-NULL it does
pTileSet->m_pResTiles[nTile]->m_nVRamFlags &= ~2 --
m_pResTiles at CInfTileSet+0xB4 (0x5cc029), nTile at defs+esi+0 (0x5cc02f),
[m_nVRamFlags at CResInfTile+0x70] anded as a single BYTE with 0xFD
(0x5cc034 and byte ptr [eax+0x70], 0xfd).  m_nVTiles <= 0 skips the loop
(0x5cc015 test / 0x5cc017 jle).

Zero stubs.  ours' m_nVRamFlags is `unsigned char` at +0x70
(src/CInfinity.h), so ours ANDs the same byte lane.  The 0xA5A5A5xx seed
proves only the low byte is touched on both sides.  exe pins
0x0/0x8/0xC-stride/0xB4/0x70; ours reads every offset live from the build PDB
(layout.our_offsets / nested_offset).  Sets: empty and negative counts (no
writes), a mixed pass with a NULL pTileSet gap, a repeated-cell pass, and the
byte-lane proof.
"""

import struct

CASE = {
    'name': 'CVRamPool::InvalidateAll',
    'short': 'clear VRAM-touched bit through the tileset chain; byte-lane AND',
    'exe': 0x5CC010,
    'ours': '?InvalidateAll@CVRamPool@@QAEXXZ',
    'convention': 'thiscall',
    # class-less: CVRamPool has no exe layout record and the function never
    # writes into `this` (the compared lanes live in the def/tileset/tile
    # heap blocks, which both sides allocate identically)
    'this_class': None,
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'field_map': {},
    'extra': {},
    'returns': 'void',
}

# Ours locks the pool of video memory tiles (VRamPoolGuard); the exe does not.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)


def _offs(side, pe):
    """(vtiles_off, defs_off, ntile_off, ptset_off, restiles_off, flags_off)."""
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets
        return (oo(pdb, 'CVRamPool')['m_nVTiles'][0],
                oo(pdb, 'CVRamPool')['m_pTileDefs'][0],
                layout.nested_offset(pdb, 'TileDefinition', ('nTile',)),
                layout.nested_offset(pdb, 'TileDefinition', ('pTileSet',)),
                oo(pdb, 'CInfTileSet')['m_pResTiles'][0],
                oo(pdb, 'CResInfTile')['m_nVRamFlags'][0])
    return 0x0, 0x8, 0x0, 0x8, 0xB4, 0x70


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    vt_off, df_off, nt_off, ps_off, rt_off, fl_off = _offs(side, pe)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    pool = blk_alloc(size)
    defs = blk_alloc(12 * 4)
    ts = blk_alloc(0xB8)
    rt = blk_alloc(4 * 2)
    rA = blk_alloc(0x74)
    rB = blk_alloc(0x74)

    m = Machine(side, pe, addrs[side], 'thiscall', pool, size, [])

    m.uc.mem_write(pool + vt_off, p('<i', inp['vt']))
    m.uc.mem_write(pool + df_off, p('<I', defs))
    m.uc.mem_write(ts + rt_off, p('<I', rt))
    m.uc.mem_write(rt, p('<2I', rA, rB))
    for i, (n, tset) in enumerate(inp['defs']):
        m.uc.mem_write(defs + 12 * i + nt_off, p('<i', n))
        m.uc.mem_write(defs + 12 * i + ps_off, p('<I', ts if tset else 0))
    # junk refs/nRefCount stay untouched by both sides (compared as-is)
    for i in range(4):
        m.uc.mem_write(defs + 12 * i + 4, p('<I', 0x7C00 + i))
    if inp.get('ff'):
        m.uc.mem_write(rA + fl_off, p('<I', 0xA5A5A5FF))
    if inp.get('bit'):
        m.uc.mem_write(rB + fl_off, p('<I', 0x2))
    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m


SETS = {
    # m_nVTiles == 0: loop skipped, junk defs untouched
    'A-empty': dict(vt=0, defs=[(0, 1), (0, 0), (1, 1), (1, 0)],
                    ff=True, bit=True),
    # negative count takes the same jle, nothing written
    'B-negative': dict(vt=-3, defs=[(0, 1)], ff=True),
    # mixed pass: rA (0xFF -> 0xFD), rB (0x02 -> 0x00), NULL gap skipped,
    # rB again (stays 0x00)
    'C-mixed': dict(vt=4, defs=[(0, 1), (1, 1), (0, 0), (1, 1)],
                    ff=True, bit=True),
    # both defs hit the same cell: the AND is idempotent
    'D-repeat': dict(vt=2, defs=[(0, 1), (0, 1)], ff=True),
    # byte-lane proof: 0xA5A5A5xx upper bytes survive on both sides
    'E-high-bytes': dict(vt=1, defs=[(0, 1)], ff=True),
}
