"""0x5D2B90 CInfTileSet::ReadyTexture -- differential emu case.

exe: thiscall, ret 0x1C; (nTextureId, nTile, nStencilTile, &tileCode
TILE_CODE, nDualTileCode BYTE, a9, dwFlags).  Flow (listing):

  flags:    0x5d2b90 mov eax,[0x85192c] (TRANSLUCENT == 2),
            0x5d2b9a test [esp+0x28],eax.  TRANSLUCENT set ->
            0x5d2ba5 ebp = [0x8b28b8] (WATER_ALPHA == 128) and
            0x5d2bad-0x5d2bb7 ebx = setne/dec/and 2 ==
            (nStencilTile == -1) ? 2 : 0; clear -> 0x5d2bb9 ebx = 0,
            ebp = 0xff.
  res pick: 0x5d2bc0 mov al,[esp+0x24] (nDualTileCode) then
            eax = [esi+0xb4][nTile] (m_pResTiles) --
            nDualTileCode == 0 (0x5d2bc8) or == [0x851930] == 1
            (0x5d2c1d): CVidTile::SetRes 0x7B1770(m_pResTiles[nTile]);
            == [0x851931] == 2 (0x5d2c65) or == [0x851932] == 4
            (0x5d2c93): SetRes([res+0x6c]) = m_pDualTileRes;
            anything else: 0x5d2cf3 push 0x10f/strings, call assert
            0x780c00, then POPS AND RET -- the exe RETURNS without
            reaching ReadyTexture.
  tails:    cmp edi,-1 (nStencilTile); stencil != -1 ->
            CVidTile::ReadyTexture 0x7C61D0(nTextureId, pResStencil,
            ebx, ebp) with the pushes at 0x5d2be5-0x5d2bfc /
            0x5d2c8d-0x5d2cd2; stencil == -1 ->
            CVidTile::ReadyTexture 0x7C5F60(nTextureId, ebx, ebp) with
            the pushes at 0x5d2c42-0x5d2ce7; the callee's return is
            ReadyTexture's.

FINDING (ours src/CInfinity.cpp ~720): ours passed the caller's raw
dwFlags to both CVidTile::ReadyTexture calls -- dwTextureFlags was a
dead store -- so a TRANSLUCENT request WITH a stencil tile reached the
inner blit with the CVidImage TRANSLUCENT bit still set where the exe
clears it (ebx = 0 whenever nStencilTile != -1).  Sets t4/t7 drive
exactly that (dwf=2, nst=1 -> exe inner flags 0, ours pre-fix 2); fix
e7633c641 passes dwTextureFlags, citing the tail-push sites above.

Disclosed UNDRIVEN: the assert arm (nDualTileCode not in {0,1,2,4}).
exe: assert helper 0x780c00 then ret 0x1c without calling
ReadyTexture; ours: UTIL_ASSERT(FALSE) then FALLS THROUGH to the
ReadyTexture call -- a real flow divergence in a cannot-happen arm
that cannot be made EQUAL without stepping around it, so it is not
driven (row-26 0x797A30 nSurface==-1 precedent).

Stubs: CVidTile::SetRes 0x7B1770 / 4-arg CVidTile::ReadyTexture
0x7C61D0 / 2-arg CVidTile::ReadyTexture 0x7C5F60 are observed `code`
stubs at the real addresses both sides (ours resolved from the build
map by mangle); their recorded arg streams are the check -- SetRes's
CResTile* token separates the m_pResTiles[nTile] arms (t1/t2/t5/t7)
from the m_pDualTileRes arms (t3/t4/t6), ReadyTexture's arg list pins
(nTextureId, [stencil], dwTextureFlags, dwAlpha).  SetRes is void
(ret 0), both ReadyTexture overloads ret 1 so bResult == 1 is the
compared return.

Layout: CInfTileSet no vptr (this_size 0xC0, c5cb4a0); only
m_pResTiles is dereferenced ([esi+0xb4] exe, ours live PDB offset).
CResTile::m_pDualTileRes exe offset 0x6C (0x5d2c7a mov eax,[edx+0x6c])
== ours' /* 006C */ CInfinity.h, still resolved LIVE from the PDB.
Each tile[1] points its m_pDualTileRes at the distinct dblk block so
the dual arms' SetRes token differs from the single arms'.  The
TRANSLUCENT/WATER_ALPHA/byte_851930-32 constants are static .data in
BOTH images with identical bytes (0x85192c=2, 0x8b28b8=128,
0x851930=01 02 04 00, dumped from the exe and ours' .data) -- each
side reads its own, no planting.  nDualTileCode kept <= 0xFF so the
exe's raw dword stack slot compares against ours' BYTE parameter.
"""

CASE = {
    'name': 'CInfTileSet::ReadyTexture',
    'short': 'InfTileSet::ReadyTexture dual/stencil pick',
    'exe': 0x5D2B90,
    'ours': ('map',
             '?ReadyTexture@CInfTileSet@@QAEHHHHABUTILE_CODE@@EHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'setres_orig': 0x7B1770,         # CVidTile::SetRes(CResTile*)
        'rt4_orig': 0x7C61D0,            # CVidTile::ReadyTexture(H,PAVCResTile,II)
        'rt2_orig': 0x7C5F60,            # CVidTile::ReadyTexture(H,II)
        'setres_ours': ('map',
                        '?SetRes@CVidTile@@QAEXPAVCResTile@@@Z'),
        'rt4_ours': ('map',
                     '?ReadyTexture@CVidTile@@QAEHHPAVCResTile@@II@Z'),
        'rt2_ours': ('map', '?ReadyTexture@CVidTile@@QAEHHII@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    tablk = blk_alloc(0x40)
    arr = tablk + 0x10
    tile = blk_alloc(0x80)
    dblk = blk_alloc(0x10)         # m_pDualTileRes target token
    tcblk = blk_alloc(0x10)        # &tileCode (unused by the body)
    cells = {k: blk_alloc(4) for k in
             ('tid', 'nt', 'nst', 'dual', 'a9', 'dwf')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                # list order == exe stack order (start() pushes element
                # 0 to [ESP+4]): nTextureId, nTile, nStencilTile,
                # &tileCode, nDualTileCode, a9, dwFlags
                [('tid', cells['tid'], 4, 'val'),
                 ('nt', cells['nt'], 4, 'val'),
                 ('nst', cells['nst'], 4, 'val'),
                 ('tcode', tcblk, 0x10, 'ref'),
                 ('dual', cells['dual'], 4, 'val'),
                 ('a9', cells['a9'], 4, 'val'),
                 ('dwf', cells['dwf'], 4, 'val')])
    for n, v in (('tid', inp.get('tid', 5)), ('nt', 1),
                 ('nst', inp.get('nst', -1)),
                 ('dual', inp.get('dual', 0)),
                 ('a9', inp.get('a9', 7)),
                 ('dwf', inp.get('dwf', 0))):
        m.uc.mem_write(cells[n], p('<i', v))
    m.uc.mem_write(tcblk, p('<4s', b'ABCD'))

    # tile array: arr[1] = tile (both the nTile and the nStencilTile
    # index); tile's m_pDualTileRes -> dblk
    if side == 'orig':
        moff = {'m_pResTiles': (0xB4,)}
        toff = {'m_pDualTileRes': (0x6C,)}
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        moff = layout.our_offsets(pdb, 'CInfTileSet')
        toff = layout.our_offsets(pdb, 'CResInfTile')
    m.uc.mem_write(this + moff['m_pResTiles'][0], p('<I', arr))
    m.uc.mem_write(arr + 4, p('<I', tile))
    m.uc.mem_write(tile + toff['m_pDualTileRes'][0], p('<I', dblk))

    # observed direct callees -- the recorded streams are the check
    m.add_stub({'name': 'CVidTile::SetRes', 'addr': addrs['setres_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None] * 2,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidTile::ReadyTexture4',
                'addr': addrs['rt4_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None] * 5,
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidTile::ReadyTexture2',
                'addr': addrs['rt2_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None] * 4,
                'default': {'ret': 1}})
    return m


SETS = {
    # single res, no TRANSLUCENT: SetRes(tile), ReadyTexture2(5, 0, 255)
    't1-single-notrans': dict(dual=0, dwf=0, nst=-1),
    # byte_851930 arm: SAME SetRes(tile) target as dual==0
    't2-dual1-notrans': dict(dual=1, dwf=0, nst=-1),
    # byte_851931 arm: SetRes(m_pDualTileRes) + stencil tail
    # ReadyTexture4(5, tile, 0, 255)
    't3-dual2-stencil': dict(dual=2, dwf=0, nst=1),
    # byte_851932 arm + TRANSLUCENT WITH stencil: inner flags 0
    # (stencil kills the bit) but alpha = WATER_ALPHA -- ours pre-fix
    # passed raw dwFlags 2 here
    't4-dual4-trans-stencil': dict(dual=4, dwf=2, nst=1),
    # TRANSLUCENT, no stencil: ReadyTexture2(5, 2, 128)
    't5-trans-nostencil': dict(dual=0, dwf=2, nst=-1),
    # dual res + TRANSLUCENT, no stencil: SetRes(dblk) +
    # ReadyTexture2(5, 2, 128)
    't6-dual2-trans-nostencil': dict(dual=2, dwf=2, nst=-1),
    # THE FINDING set, single-res shape: TRANSLUCENT WITH stencil --
    # exe inner flags 0, ours pre-fix 2 (raw dwFlags)
    't7-single-trans-stencil': dict(dual=0, dwf=2, nst=1),
}
