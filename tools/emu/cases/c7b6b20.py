"""0x7B6B20 CVidBlitter::SoftLockSurfaces(surface, destRect, srcSurface, srcRect)
[thiscall -> HRESULT].

Takes the dest and src locks for the software blitter:

  dest 0x7b6b2d  m_destDesc.dwSize = 0x6c; Lock(destRect, &m_destDesc,
                 FLAGS_D, NULL) through [dest_vtbl+0x64]
  retry          while Lock == DDERR_WASSTILLDRAWING (0x887601c2,
                 0x7b6b43): g_pChitin->pActiveEngine->pVidMode
                 ->RestoreSurfaces() ([eax+4] -> [[vtable]+0x100],
                 0x7b6bfa-0x7b6c0e); while == DDERR_SURFACEBUSY
                 (0x887601ae, 0x7b6b73) relock
  dest-fail      0x7b6b7e-0x7b6bcf switch: E_OUTOFMEMORY (0x8007000e)
                 -> 0x88760037 (0x7b6b8a -> 0x7b6c6a);
                 0x80070057 / 0x88760082 / 0x887601c2 / 0x8876021c ->
                 raw; else DDERR_GENERIC (0x80004005)
  src 0x7b6bd2   m_srcDesc.dwSize = 0x6c; Lock(srcRect, &m_srcDesc,
                 FLAGS_S, NULL) through [src_vtbl+0x64]; same retry loops
  src-fail       0x7b6c2f Unlock(dest, m_destDesc.lpSurface) via
                 [dest_vtbl+0x80], then 0x7b6c3d-0x7b6c8e switch:
                 0x8007000e -> 0x88760037 (0x7b6c6a);
                 0x80070057 / 0x88760082 / 0x887601c2 / 0x8876021c ->
                 raw; else DDERR_GENERIC
  success        0x7b6c96 m_pDestSurface = m_destDesc.lpSurface;
                 m_pSrcSurface = m_srcDesc.lpSurface; return DD_OK

FINDINGS (ours pre-fix, both confirmed in our listing):

  F1 Lock flags: exe pushes FLAGS_D=0x21 = DDLOCK_WAIT|DDLOCK_WRITEONLY
     (0x7b6b32) and FLAGS_S=0x11 = DDLOCK_WAIT|DDLOCK_READONLY
     (0x7b6be0); ours pushes 7 (0x81c587) and 0x801 (0x81c5f2) -- the
     DDSD_CAPS|... names, i.e. the wrong constant family entirely.
  F2 retry key: exe retries on 0x887601c2 (0x7b6b43/0x7b6bf2); ours
     retries on 0x8876021c (0x81c598/0x81c60a) -- our
     platform/ddraw_shim.h defines DDERR_WASSTILLDRAWING as 0x8876021C,
     but the exe's 0x887601C2 is the real DDERR_WASSTILLDRAWING
     (corroborated by SoftColorFill 0x7b70f2, same family).
  F3 dest-fail mapping: ours returns the raw hr for every dest failure
     (0x81c5d8 -> raw epilogue 0x81c6b2); the exe maps 0x8007000e ->
     0x88760037 and DDERR_GENERIC for unknown codes.
  F4 src-fail mapping: ours maps 0x8007000e -> raw 0x8007000e
     (0x81c665) where the exe maps it to 0x88760037 (0x7b6c45 ->
     0x7b6c6a), and ours turns 0x887601c2/0x8876021c into
     DDERR_GENERIC (0x81c665 cmovne chain) where the exe passes them
     through raw (0x7b6c73-0x7b6c81); ours also folds INVALIDOBJECT
     into INVALIDPARAMS where the exe passes it raw.

The src switch's 0x887601c2/0x8876021c raw arms are dead from Lock's own
return (the retry loop intercepts 0x887601c2 first) but are replicated.

Fixtures: both surfaces are fake COM objects whose vtables carry the
Lock/Unlock slots at the offsets each binary actually reads (exe
+0x64/+0x80, our shim IDirectDrawSurface +8/+0xc); all four offsets are
planted identically on both sides so the build-time plants match and
each side is forced to dispatch through its own compiled slot.  The
RestoreSurfaces chain is driven by plants ([chi+0x3c4]=engine,
[engine+4]=vidmode, [vidmode]=vtable, slot 0x100 = intercept): the exe
inlines the chain, ours calls its real CChitin::GetCurrentVideoMode
(0x597E00 body, returns pActiveEngine->pVidMode) -- both sides end at
the same thiscall stub.  m_destDesc/m_srcDesc.lpSurface (this+0x2a /
+0x96) are preseeded with sentinels the real Lock would fill in, so the
success stores and the Unlock argument are observed without modelling
the stub's own writes.  Stub behaviour (rets scripts) is identical on
both sides; only the calling conventions differ (COM stdcall vs our
shim's thiscall).

Expected: DIFF pre-fix on the flag/mapping sets, EQUAL on retry-only
sets; after the src fix, EQUAL on all sets.
"""

CASE = {
    'name': 'CVidBlitter::SoftLockSurfaces',
    'short': 'blitter-softlocksurfaces',
    'exe': 0x7B6B20,
    'ours': ('map', '?SoftLockSurfaces@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    from layout import our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CVidBlitter')
        assert oo['m_destDesc'][0] == 0x06
        assert oo['m_srcDesc'][0] == 0x72
        assert oo['m_pSrcSurface'][0] == 0xDE
        assert oo['m_pDestSurface'][0] == 0xE2
        och = our_offsets(pdb, 'CChitin')
        assert och['pActiveEngine'][0] == 0x3C4
        off_eng = och['pActiveEngine'][0]
        off_vmode = our_offsets(pdb, 'CWarp')['pVidMode'][0]
        assert off_vmode == 4
    else:
        off_eng = 0x3C4
        off_vmode = 4

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    d_rect = blk_alloc(16)
    s_rect = blk_alloc(16)
    d_surf = blk_alloc(0x40)
    d_vtbl = blk_alloc(0x100)
    s_surf = blk_alloc(0x40)
    s_vtbl = blk_alloc(0x100)
    engine = blk_alloc(0x40)
    vmode = blk_alloc(0x40)
    r_vtbl = blk_alloc(0x120)
    chi = blk_alloc(0x1000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('lpDDSurface', d_surf, 0x40, 'ref'),
                 ('lpDestRect', d_rect, 16, 'ref'),
                 ('lpDDSrcSurface', s_surf, 0x40, 'ref'),
                 ('lpSrcRect', s_rect, 16, 'ref')])

    m.uc.mem_write(a('chitin'), struct.pack('<I', chi))
    m.uc.mem_write(chi + off_eng, struct.pack('<I', engine))
    m.uc.mem_write(engine + off_vmode, struct.pack('<I', vmode))
    m.uc.mem_write(vmode, struct.pack('<I', r_vtbl))
    # RestoreSurfaces is vtable slot +0x100; the intercept is scratch space
    # in the same block, so any other slot dispatch faults.
    m.uc.mem_write(r_vtbl + 0x100, struct.pack('<I', r_vtbl + 0x110))
    m.uc.mem_write(d_surf, struct.pack('<I', d_vtbl))
    m.uc.mem_write(s_surf, struct.pack('<I', s_vtbl))
    # Lock/Unlock slots: exe COM +0x64/+0x80, our shim +8/+0xc -- all four
    # planted identically both sides; each side dispatches through its own
    # compiled offset (the other slots are never read).
    for slot, v in ((8, 0x90), (0xC, 0x94), (0x64, 0x90), (0x80, 0x94)):
        m.uc.mem_write(d_vtbl + slot, struct.pack('<I', d_vtbl + v))
    for slot in (8, 0x64):
        m.uc.mem_write(s_vtbl + slot, struct.pack('<I', s_vtbl + 0x90))
    # lpSurface of each desc (this+0x24 into the DDSURFACEDESC): what a
    # real Lock fills in, preseeded so the success stores and the Unlock
    # argument are observed without modelling the stub's writes.
    m.uc.mem_write(this + 0x06 + 0x24, struct.pack('<I', 0x00450000))
    m.uc.mem_write(this + 0x72 + 0x24, struct.pack('<I', 0x00450004))
    m.uc.mem_write(d_rect, struct.pack('<4I', 1, 2, 3, 4))
    m.uc.mem_write(s_rect, struct.pack('<4I', 5, 6, 7, 8))

    lock = {'kind': 'code', 'conv': 'stdcall' if side == 'orig' else 'thiscall',
            'nargs': 5 if side == 'orig' else 4,
            'pop': 20 if side == 'orig' else 16,
            'default': {'ret': 0}}
    m.add_stub(dict(lock, name='IDDSurf::Lock(dest)', addr=d_vtbl + 0x90,
                    rets=list(inp['dest'])))
    m.add_stub(dict(lock, name='IDDSurf::Lock(src)', addr=s_vtbl + 0x90,
                    rets=list(inp['src'])))
    m.add_stub({'name': 'IDDSurf::Unlock(dest)', 'kind': 'code',
                'addr': d_vtbl + 0x94,
                'conv': 'stdcall' if side == 'orig' else 'thiscall',
                'nargs': 2 if side == 'orig' else 1,
                'pop': 8 if side == 'orig' else 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidMode::RestoreSurfaces', 'kind': 'code',
                'addr': r_vtbl + 0x110, 'conv': 'thiscall', 'nargs': 0,
                'default': {'ret': 0}})
    return m


W2, BUSY = 0x887601C2, 0x887601AE
OOM, INVP, INVO, E21C = 0x8007000E, 0x80070057, 0x88760082, 0x8876021C
UNK, D37 = 0x12345678, 0x88760037

SETS = {
    'ok':                dict(dest=[0, 0], src=[0]),
    'dest-w2-retry':     dict(dest=[W2, 0], src=[0]),
    'dest-w2x2-retry':   dict(dest=[W2, W2, 0], src=[0]),
    'dest-busy-retry':   dict(dest=[BUSY, 0], src=[0]),
    'dest-busy-w2':      dict(dest=[BUSY, W2, 0], src=[0]),
    'dest-oom':          dict(dest=[OOM], src=[0]),
    'dest-invparams':    dict(dest=[INVP], src=[0]),
    'dest-invobject':    dict(dest=[INVO], src=[0]),
    'dest-21c-raw':      dict(dest=[E21C], src=[0]),
    'dest-unknown':      dict(dest=[UNK], src=[0]),
    'src-w2-retry':      dict(dest=[0], src=[W2, 0]),
    'src-busy-retry':    dict(dest=[0], src=[BUSY, 0]),
    'src-oom':           dict(dest=[0], src=[OOM]),
    'src-invparams':     dict(dest=[0], src=[INVP]),
    'src-invobject':     dict(dest=[0], src=[INVO]),
    'src-21c-raw':       dict(dest=[0], src=[E21C]),
    'src-37-raw':        dict(dest=[0], src=[D37]),
    'src-unknown':       dict(dest=[0], src=[UNK]),
    'dest-busy-src-oom': dict(dest=[BUSY, 0], src=[OOM]),
}
