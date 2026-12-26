"""Case 0x795630 CVideo::SetExclusiveMode(BOOLEAN).

exe (iwd2.exe 0x795630, __thiscall, BYTE arg, ret 4):
  arg==0 windowed arm (0x79563B): guard m_bExclusiveMode 0x162==1
  (0x79563B/0x795642), m_bFullscreen 0x163==1 (0x795648), m_pDirectDraw2
  0x146 non-null (0x795655-0x79565D, null -> done, flag untouched), then
  vtbl call *(0x146) slot +0x50 (this=m_pDirectDraw2, m_hWnd 0x164,
  DDSCL_NORMAL=8) at 0x795663-0x79566F; failure -> UtilAssert(0x218,...)
  0x780C00 (0x795676-0x79568C, RETURNS); success -> m_bExclusiveMode=0
  (0x79568F).
  arg==1 exclusive arm (0x79569A): reject arg!=1 (0x79569C), require
  m_bExclusiveMode==0 (0x79569E/0x7956A6) and m_bFullscreen==1
  (0x7956A8); m_hWnd==NULL (0x7956B1-0x7956B9) skips the call but STILL
  sets the flag (0x7956E7); else vtbl call slot +0x50 (m_hWnd,
  DDSCL_FULLSCREEN|DDSCL_EXCLUSIVE=0x11) at 0x7956BB-0x7956C7; failure ->
  UtilAssert(0x220,...) (0x7956CE-0x7956E4); m_bExclusiveMode=1
  (0x7956E7).
  any other arg -> no-op (0x79569C jne 0x7956EE).

ours (CVideo::SetExclusiveMode 0x8265F0):
  switch over FALSE/TRUE, same guards, same arms, same flag writes:
  windowed 0x82664D-0x82667A (null m_pDirectDraw2 -> done, untouched
  0x826667), exclusive 0x826614-0x826641 (hWnd NULL -> set flag without
  call 0x82662D->0x826641; NO m_pDirectDraw2 null guard, same UB as exe),
  other args -> done 0x826612.  Documented deltas:
    * vtable slot: ours' ddraw shim (src/platform/ddraw_shim.h) models
      the interfaces as plain C++ classes, so SetCooperativeLevel sits at
      slot +0xC (0x82663A/0x826673) where the exe's COM object uses
      +0x50 (0x79566F/0x7956C7).  Same method, same args, object-internal
      slot number -- each side is seeded with its own slot.
    * assert target: ours' UTIL_ASSERT is noreturn (0x82669B/0x826685,
      src line numbers 0x130/0x13C) where the exe's UtilAssert 0x780C00
      returns and the windowed arm then clears the flag anyway
      (0x79568F).  Not exercised: failure sets would abort ours at the
      int3 after the assert (0x8266B1).  Known project-wide macro
      convention (Task 117r waiver).

Stubs: IDirectDraw2::SetCooperativeLevel synthetic at STUB_PAGE+0x400 on
both sides via a synthetic vtable (dd2 block -> vt block, all other slots
tripwires), returns DD_OK (stub default ret 0).  Recorded call args
(this, m_hWnd, mode) are identical constants on both sides; exe records
cdecl-style (this on stack), ours thiscall (ecx).  UtilAssert unstubbed
(unreached on all sets).
"""

from pathlib import Path

CASE = {
    'name': 'CVideo::SetExclusiveMode',
    'short': 'CVideo::SetExclusiveMode',
    'exe': 0x795630,
    'ours': 'CVideo::SetExclusiveMode',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_bExclusiveMode', 'm_bFullscreen', 'm_pDirectDraw2',
                'm_hWnd'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'void',
    'extra': {},
}

SETS = {
    'clear-ok':       {'b': 0, 'excl': 1, 'fs': 1, 'dd2': 1, 'hwnd': 0x1A2B3C4D},
    'clear-notex':    {'b': 0, 'excl': 0, 'fs': 1, 'dd2': 1, 'hwnd': 0x1A2B3C4D},
    'clear-notfs':    {'b': 0, 'excl': 1, 'fs': 0, 'dd2': 1, 'hwnd': 0x1A2B3C4D},
    'clear-dd2null':  {'b': 0, 'excl': 1, 'fs': 1, 'dd2': 0, 'hwnd': 0x1A2B3C4D},
    'set-ok':         {'b': 1, 'excl': 0, 'fs': 1, 'dd2': 1, 'hwnd': 0x1A2B3C4D},
    'set-already':    {'b': 1, 'excl': 1, 'fs': 1, 'dd2': 1, 'hwnd': 0x1A2B3C4D},
    'set-notfs':      {'b': 1, 'excl': 0, 'fs': 0, 'dd2': 1, 'hwnd': 0x1A2B3C4D},
    'set-hwndnull':   {'b': 1, 'excl': 0, 'fs': 1, 'dd2': 1, 'hwnd': 0},
    'set-arg2':       {'b': 2, 'excl': 0, 'fs': 1, 'dd2': 1, 'hwnd': 0x1A2B3C4D},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x400)
    dd2 = blk_alloc(0x10)       # fake IDirectDraw2 (shim class on ours)
    vt = blk_alloc(0x100)       # its vtable
    cell = blk_alloc(8)
    SCLV = STUB_PAGE + 0x400
    TRIP = STUB_PAGE + 0x800

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_excl = layout.nested_offset(pdb, 'CVideo', ('m_bExclusiveMode',))
        o_fs = layout.nested_offset(pdb, 'CVideo', ('m_bFullscreen',))
        o_dd2 = layout.nested_offset(pdb, 'CVideo', ('m_pDirectDraw2',))
        o_hwnd = layout.nested_offset(pdb, 'CVideo', ('m_hWnd',))
    else:
        o_excl, o_fs, o_dd2, o_hwnd = 0x162, 0x163, 0x146, 0x164

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bExclusiveMode', cell, 4, 'val')])

    dd2val = dd2 if inp['dd2'] else 0
    m.uc.mem_write(cell, pack('<I', inp['b']))   # 'val' arg: start() reads it
    m.uc.mem_write(this + o_excl, pack('<B', inp['excl']))
    m.uc.mem_write(this + o_fs, pack('<B', inp['fs']))
    m.uc.mem_write(this + o_dd2, pack('<I', dd2val))
    m.uc.mem_write(this + o_hwnd, pack('<I', inp['hwnd']))
    m.uc.mem_write(dd2, pack('<I', vt))
    for k in range(0x100 // 4):
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIP))
    # SetCooperativeLevel at each image's own slot: exe COM +0x50,
    # ours shim class +0xC (see docstring).
    m.uc.mem_write(vt + (0x50 if side == 'orig' else 0x0C),
                   pack('<I', SCLV))

    m.add_stub({'name': 'SetCooperativeLevel', 'kind': 'code',
                'addr': SCLV,
                'conv': 'cdecl' if side == 'orig' else 'thiscall',
                'nargs': 3 if side == 'orig' else 2,
                'pop': 0xC if side == 'orig' else 8,
                'rets': [0]})
    m.add_stub({'name': 'vtable-tripwire', 'kind': 'code',
                'addr': TRIP, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': []})
    return m
