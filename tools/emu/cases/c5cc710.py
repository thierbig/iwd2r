"""0x5CC710 CInfinity::~CInfinity -- differential emu case.

exe: thiscall, plain ret (no stack args), SEH-framed.  Listing
/tmp/task113/5CC710.asm (end 0x5CC7E1); ours src/CInfinity.cpp
`// 0x5CC710` (no explicit member-dtor calls in source -- MSVC emits
them implicitly, reverse declaration order).  Shape:

  gate:    [this+0x2C] bWEDDemanded nonzero -> FreeWED(this) 0x5CE020
           (0x5cc737/0x5cc741; return value discarded).
  zeroing: the scalar wipe, exe store order 0x5CC74C-0x5CC78E:
           rViewPort 0x48/4c/50/54, field_20, nAreaX/Y 0x80/84,
           nOffsetX/Y 0x30/34, nNewX/Y 0x40/44, nTilesX/Y 0x38/3c,
           nVisibleTilesX/Y 0x78/7c, pResWED 0x14 = NULL,
           pVRPool 0x18 = NULL -- same order as ours' source body.
  members: exe dtor order (reverse declaration, offsets descending):
           CVidBitmap::~CVidBitmap 0x7b2db0 (ecx=this+0x1c6,
           m_vbMessageScreen) 0x5cc795; CCriticalSection INLINE at
           this+0x16c (edi): vtable 0x848218 store (zapped by
           vptr_norm), `push edi+8; call [0x8472D0]` DeleteCriticalSection
           (stubbed inline_ok), FUN_7e6c89(ecx=edi) runs real -- stores
           vtable 0x85FC44 (zapped), zeroes [+4] and skips its
           CloseHandle [0x847320] branch on the 0 seed (c54d360 rule);
           CSound::~CSound 0x7a8e20 (ecx=this+0xb8, sndThunder)
           0x5cc7c9.  Ours' compiled dtor calls the real
           ??1CVidBitmap / ??1CSound / ??1CCriticalSection stubs with
           the same receivers (ECX compared).
  tail:    SEH restore + plain ret.  Ours' CCriticalSection dtor is
           UAE (virtual) and 32-byte: with the member seeded 0/0 its
           operator delete([+4], 0x30) -> free(0) is a no-op via the
           api-ms-win-crt-heap 'free' import (inline_ok, c54d360).

Fixture: bWEDDemanded + every wiped member planted via ctx['off']
per side; junk sets make the wipe an observed 0<-value transition
instead of 0<-0.  this_size: exe 0x1D0, ours ends 0x2A0 ->
EQUAL(layout) verdicts (c5d1100 rule).
"""

CASE = {
    'name': 'CInfinity::~CInfinity',
    'short': 'infinity dtor: FreeWED gate, scalar wipe, member dtors',
    'exe': 0x5CC710,
    'ours': 'CInfinity::~CInfinity',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('bWEDDemanded', 'pResWED', 'pVRPool', 'field_20',
                'nOffsetX', 'nOffsetY', 'nTilesX', 'nTilesY',
                'nNewX', 'nNewY', 'rViewPort',
                'nVisibleTilesX', 'nVisibleTilesY',
                'nAreaX', 'nAreaY', 'm_currentPosCritSect'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'fw_orig': 0x5CE020,          # CInfinity::FreeWED
        'fw_ours': ('map', '?FreeWED@CInfinity@@QAEHXZ'),
        'vb_orig': 0x7B2DB0,          # CVidBitmap::~CVidBitmap
        'vb_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
        'snd_orig': 0x7A8E20,         # CSound::~CSound
        'snd_ours': ('map', '??1CSound@@UAE@XZ'),
        # ours' CCriticalSection dtor frees its CRITICAL_SECTION blob:
        # api-ms-win-crt-heap-l1-1-0.dll!free (c54d360 precedent)
        'free_ours': ('import', 'free'),
    },
    'returns': 'void',
}

JUNK = {
    'pResWED': 0x1111, 'pVRPool': 0x2222, 'field_20': 0x7,
    'nOffsetX': 11, 'nOffsetY': 13, 'nTilesX': 15, 'nTilesY': 17,
    'nNewX': 19, 'nNewY': 23,
    'nVisibleTilesX': 43, 'nVisibleTilesY': 47,
    'nAreaX': 53, 'nAreaY': 59,
}
JUNK_VP = (29, 31, 37, 41)


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [])

    m.uc.mem_write(inf + off['bWEDDemanded'],
                   p('<I', inp.get('wed', 1)))
    if inp.get('junk'):
        for name, val in JUNK.items():
            m.uc.mem_write(inf + off[name], p('<I', val))
        m.uc.mem_write(inf + off['rViewPort'], p('<4i', *JUNK_VP))
    # CCriticalSection tail seeded 0/0: exe's inline Delete +
    # FUN_7e6c89 keep [+4] at 0 (CloseHandle branch dead); ours' dtor
    # operator-delete([+4]) -> free(0) no-op (c54d360 rule).
    m.uc.mem_write(inf + off['m_currentPosCritSect'], p('<II', 0, 0))

    m.add_stub({'name': 'CInfinity::FreeWED', 'kind': 'code',
                'addr': addrs['fw_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
                'addr': addrs['vb_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    if side == 'orig':
        # exe CCriticalSection tail IAT slots (never driven with the
        # 0 seed; inline_ok like c54d360)
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D0, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
        m.add_stub({'name': 'CloseHandle', 'kind': 'iat',
                    'addr': 0x847320, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
    else:
        # ours' CCriticalSection dtor: operator delete(blob, 0x30)
        # pops its own cdecl arg via pop ecx, so the stub pops nothing
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True})
    return m


SETS = {
    # bWEDDemanded=1 + junk: FreeWED fires, wipe observed as 0<-value
    'A-wed-junk': dict(wed=1, junk=True),
    # bWEDDemanded=0: no FreeWED, wipe still runs on junk
    'B-nowed-junk': dict(wed=0, junk=True),
    # clean object: every store writes 0 over 0
    'C-wed-clean': dict(wed=1),
    # test eax,eax boundary: high positive still takes the gate
    'D-wed-max-junk': dict(wed=0x7FFFFFFF, junk=True),
    # negative (sign bit set) still nonzero
    'E-wed-neg-junk': dict(wed=0xFFFFFFFF, junk=True),
    # gate closed on an already-clean object: dtors only
    'F-nowed-clean': dict(wed=0),
}
