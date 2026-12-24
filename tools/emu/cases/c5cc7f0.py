"""CInfinity::AttachWED(CResWED*, WORD, BYTE) -- exe 0x5CC7F0, 356 instrs.

exe flow (annotated disasm):
  0x5CC850  FreeWED on the old pResWED (gated by pResWED != 0)
  0x5CC86D  Demand on the incoming CResWED; store pResWED
  field stores: bWEDDemanded, nTilesX/nTilesY (layer[0] dims << 6),
                nAreaX/nAreaY, m_areaType (WORD arg)
  0x5CC8CC  operator new -> pTileSets[0] (0xBC bytes, CVidTile ctor)
  0x5CCB74  operator new in the layer loop -> pTileSets[1..4]
  0x5CC920  [0] arm gate: dayNightCode == 2 && (areaType & 0x40) picks
            the dual-tileset arm (rrDual = rrTileSet) over the plain arm
  0x5CCC04  loop dual arm: rrDualTileSet += CInfinity::RAIN_RESREF_SUFFIX
            (the static CString "R" global; exe pushes 0x8E7968)
  0x5CCC24/0x5CCC4F  CDimm::GetResID(rrTileSet/rrDualTileSet, 1003)
  0x5CCC61  loop else arm: layer name -> rrTileSet via
            CResRef::operator=(BYTE*) (memcpy 8 + uppercase all 8 bytes)
            and a CResRef("") temp for the no-dual call
  0x5CCCC3  shared CInfTileSet::SetResID(nID, rrTileSet, nDualID, rrDual)
            on pTileSets[i]; epilogue 0x5CCCD7 mov eax, 1

Layer walk: WED_LAYERHEADER stride is 0x18 (lea ecx,[eax+ebp+4], ebp
0x18 -> 0x78, names at +4 and +0xC), four iterations for layers 1..4.

Fixture:
  - CResWED arg block seeded with pLayerHeaders at +0x54 pointing at a
    blk-allocated 5-entry header table (stride 0x18; dims at +0/+2,
    tileset name at +4, second name at +0xC, "L<n>RNAME" / "DRIZZLE").
  - pTileSets[i] junk-seeded 0x100001+i (set A/C/D) so the five
    operator-new stores are transition-checked; new hands out five
    blk-allocated 0xBC blocks.
  - CResRef helpers (default ctor, char* ctor, operator=(CResRef&),
    operator=(BYTE*), operator+=) all run as shared inline_ok callables:
    their destinations are stack locals on both sides, so the recorded
    call lanes would only ever differ by frame layout.  The writes feed
    the later GetResID/SetResID pointer args, which ARE compared.
  - operator+= masks the CString argument: the exe's static global
    0x8E7968 and ours' CInfinity::RAIN_RESREF_SUFFIX object are both
    uninitialized images in the fixture, so the stub appends the
    recovered suffix b"R" (src/CInfinity.cpp:120) on both sides.  The
    CString globals' runtime contents are not compared.
  - GetResID returns a fixed 0x3EB on both sides, so the nID == -1
    UtilAssert arms never fire (the assert stub raises if they do).

ours (src/CInfinity.cpp:1102) tracks the exe arm-for-arm.  Known
suspicion left to the lanes: ours' [0]-dual arm calls SetResID(nDualID,
rrDualTileSet, 0, CResRef("")) -- the argument order looks asymmetric
against the loop dual arm; if the exe disagrees the SetResID lane
differs and that is a finding.

Not compared: each side's own EH frames, the stack-local CResRef bytes
themselves (observed only through the recorded pointer args), and the
CString global contents behind operator+= (see above).
"""

CASE = {
    'name': 'CInfinity::AttachWED',
    'short': 'attachWED: FreeWED/Demand, five new tilesets, dual/rain arms drive SetResID args',
    'exe': 0x5CC7F0,
    'ours': 'CInfinity::AttachWED',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('pTileSets', 'pResWED', 'pVRPool', 'pVidMode', 'field_20',
                'bRefreshVRamRect', 'bInitialized', 'bWEDDemanded',
                'nOffsetX', 'nOffsetY', 'nTilesX', 'nTilesY',
                'nNewX', 'nNewY', 'rViewPort', 'rVRamRect',
                'field_68', 'field_6C', 'field_70', 'field_74',
                'nVisibleTilesX', 'nVisibleTilesY', 'nAreaX', 'nAreaY',
                'nCurrentTileX', 'nCurrentTileY', 'nCurrentX', 'nCurrentY',
                'field_98', 'field_9C', 'field_A0', 'field_A4',
                'field_A8', 'field_AC', 'field_B0', 'field_B4',
                'sndThunder',
                'nCurrentLightningFrequency', 'nNextLightningFrequency',
                'field_124', 'nCurrentRainLevel', 'nNextRainLevel',
                'nCurrentSnowLevel', 'field_134', 'field_138', 'field_13C',
                'nTimeToNextThunder', 'nThunderLength',
                'bRenderCallLightning', 'nRenderLightningTimer',
                'cLightningPoint',
                'm_areaType', 'm_renderDayNightCode',
                'm_oldRenderDayNightCode', 'm_dayLightIntensity',
                'm_requestDayNightCode', 'field_15E', 'm_bResizedViewPort',
                'm_nLastTickCount', 'm_ptCurrentPosExact',
                'm_currentPosCritSect',
                'm_autoScrollSpeed', 'm_ptScrollDest', 'field_196',
                'm_nScrollDelay', 'm_bMovieBroadcast',
                'm_bStartLightning', 'm_bStopLightning',
                'm_lightningStrikeProb',
                'm_rgbRainColor', 'm_rgbLightningGlobalLighting',
                'm_rgbOverCastGlobalLighting', 'm_rgbGlobalLighting',
                'm_rgbTimeOfDayGlobalLighting', 'm_rgbTimeOfDayRainColor',
                'm_updateListenPosition', 'm_pArea', 'm_vbMessageScreen',
                'm_strMessageText', 'm_bRenderMessage', 'field_286',
                'm_nMessageEndTime', 'm_bScreenShake',
                'm_screenShakeDelta', 'm_screenShakeDecrease'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'fre_orig': 0x5CE020,
        'fre_ours': ('map', '?FreeWED@CInfinity@@QAEHXZ'),
        'dem_orig': 0x401110,
        'dem_ours': ('map', '?Demand@CResWED@@QAEPAXXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'vt_orig': 0x7B16E0,          # CVidTile::CVidTile (exe lane only)
        'vt_ours': ('map', '??0CVidTile@@QAE@XZ'),
        'its_ours': ('map', '??0CInfTileSet@@QAE@XZ'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gpc_orig': 0x8CF6D8,         # g_pChitin global
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'grid_orig': 0x786E50,
        'grid_ours': ('map', '?GetResID@CDimm@@QAEIVCResRef@@G@Z'),
        'srid_orig': 0x5CB930,
        'srid_ours': ('map', '?SetResID@CInfTileSet@@QAEHIVCResRef@@I0@Z'),
        'rrz_orig': 0x78A960,         # CResRef::CResRef()
        'rrz_ours': ('map', '??0CResRef@@QAE@XZ'),
        'rrs_orig': 0x78A990,         # CResRef::CResRef(char*)
        'rrs_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'rre_orig': 0x78AC30,         # operator=(CResRef&)
        'rre_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'rrb_orig': 0x78AC50,         # operator=(BYTE*)
        'rrb_ours': ('map', '??4CResRef@@QAE?AV0@PAE@Z'),
        'rrp_orig': 0x78ADD0,         # operator+=(CString const&)
        'rrp_ours': ('map', '??YCResRef@@QAE?AV0@ABVCString@@@Z'),
    },
    'returns': 'u32',
}

JUNK = {'pResWED': 0x1111,
        'nOffsetX': 0x55, 'nOffsetY': 0x66,
        'nTilesX': 0x111, 'nTilesY': 0x222,
        'nNewX': 0xBB, 'nNewY': 0xCC,
        'nVisibleTilesX': 0x77, 'nVisibleTilesY': 0x88,
        'nAreaX': 0x333, 'nAreaY': 0x444,
        'nCurrentTileX': 0x99, 'nCurrentTileY': 0xAA}
JUNK_BYTES = {'bWEDDemanded': 0xDD}
JUNK_WORDS = {'m_areaType': 0x5555}

# A/B run the dual arms (dayNight == 2 && areaType & 0x40); C fails the
# areaType bit, D fails the dayNightCode test -- both take the plain
# arms with the CResRef("") temp.
SETS = {
    'A': {'junk': 1, 'areaType': 0x44, 'dayNight': 2},
    'B': {'junk': 0, 'areaType': 0x44, 'dayNight': 2},
    'C': {'junk': 1, 'areaType': 0x04, 'dayNight': 2},
    'D': {'junk': 1, 'areaType': 0x44, 'dayNight': 1},
}

TS_COUNT = 5
WED_SIZE = 0x68
LAYER_STRIDE = 0x18
TS_SIZE = 0xBC


def _ret_this(machine, raw):
    return raw[0], None


def _rr_zero(machine, raw):
    machine.uc.mem_write(raw[0], b'\x00' * 8)
    return raw[0], None  # ctors return eax = this


def _rr_from_str(machine, raw):
    data = bytes(machine.uc.mem_read(raw[1], 8))
    s = data.split(b'\x00', 1)[0][:8]
    machine.uc.mem_write(raw[0], (s + b'\x00' * 8)[:8])
    return raw[0], None  # ctor returns eax = this (caller copies it by value)


def _rr_copy(machine, raw):
    data = bytes(machine.uc.mem_read(raw[2], 8))
    machine.uc.mem_write(raw[0], data)
    machine.uc.mem_write(raw[1], data)
    return raw[1], None


def _rr_from_name(machine, raw):
    data = bytearray(machine.uc.mem_read(raw[2], 8))
    for i in range(8):
        c = data[i]
        if 0x61 <= c <= 0x7A:
            data[i] = c - 0x20
    out = bytes(data)
    machine.uc.mem_write(raw[0], out)
    machine.uc.mem_write(raw[1], out)
    return raw[1], None


def _rr_append_r(machine, raw):
    # Masks the CString arg (see docstring): appends the recovered
    # suffix at the first NUL, same 8-byte truncate as the real thing.
    data = bytes(machine.uc.mem_read(raw[0], 8))
    n = data.index(0) if 0 in data else 8
    out = (data[:n] + b'R' + b'\x00' * 8)[:8]
    machine.uc.mem_write(raw[0], out)
    machine.uc.mem_write(raw[1], out)
    return raw[1], None


def _assert_never(machine, raw):
    raise AssertionError('UtilAssert fired in AttachWED: raw=%r' % (raw,))


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    wed = blk_alloc(WED_SIZE)
    layers = blk_alloc(LAYER_STRIDE * (TS_COUNT + 1))
    chitin = blk_alloc(0x800)
    at = blk_alloc(4)
    dn = blk_alloc(4)
    tss = [blk_alloc(TS_SIZE) for _ in range(TS_COUNT)]
    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('wed', wed, 4, 'ref'),
                 ('areaType', at, 4, 'val'),
                 ('dayNight', dn, 4, 'val')])

    # WED layer header table: dims at +0/+2, tileset name at +4, second
    # name at +0xC (stride 0x18, exe lea ecx,[eax+ebp+4]).
    for i in range(TS_COUNT + 1):
        base = layers + LAYER_STRIDE * i
        m.uc.mem_write(base, p('<HH', 0x11 + i, 0x22 + i))
        m.uc.mem_write(base + 4, b'L%dRNAME\x00' % (i + 1))
        m.uc.mem_write(base + 0xC, b'DRIZZLE\x00')
    m.uc.mem_write(wed + 0x54, p('<I', layers))
    m.uc.mem_write(addrs['gpc_' + side], p('<I', chitin))
    m.uc.mem_write(at, p('<HH', inp['areaType'], 0))
    m.uc.mem_write(dn, p('<BBBB', inp['dayNight'], 0, 0, 0))
    if inp['junk']:
        for name, val in JUNK.items():
            m.uc.mem_write(inf + off[name], p('<I', val))
        for name, val in JUNK_BYTES.items():
            m.uc.mem_write(inf + off[name], p('<B', val))
        for name, val in JUNK_WORDS.items():
            m.uc.mem_write(inf + off[name], p('<H', val))
        for i in range(TS_COUNT):
            m.uc.mem_write(inf + off['pTileSets'] + 4 * i,
                           p('<I', 0x100001 + i))

    m.add_stub({'name': 'CInfinity::FreeWED', 'kind': 'code',
                'addr': addrs['fre_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CResWED::Demand', 'kind': 'code',
                'addr': addrs['dem_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': wed}})
    # five tileset allocations, compared as stores into pTileSets[i]
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'rets': list(tss)})
    # exe-only lane: exe calls the CVidTile ctor inlined-open, ours
    # stubs the whole CInfTileSet ctor; both dropped from the lanes.
    m.add_stub({'name': 'CVidTile::CVidTile', 'kind': 'code',
                'addr': addrs['vt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    if side == 'ours':
        # ours' codegen stores the CTOR's return as the new-result
        # (ctor ABI returns this), so the stub must too.
        m.add_stub({'name': 'CInfTileSet::CInfTileSet', 'kind': 'code',
                    'addr': addrs['its_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': _ret_this,
                    'inline_ok': True})
    # must never fire: GetResID is stubbed to 0x3EB on both sides
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'action': _assert_never,
                'inline_ok': True})
    # the real compare payload: receivers (cDimm / pTileSets[i]),
    # the resref pointer args, and the scalar nID/nDualID slots
    # both take CResRef BY VALUE (mangled 'V' params, not 'AAV' refs):
    # GetResID(CResRef, WORD) = 3 stack dwords, SetResID(int, CResRef,
    # int, CResRef) = 6 -- the by-value copies put the resref bytes in
    # the compared arg window.
    m.add_stub({'name': 'CDimm::GetResID', 'kind': 'code',
                'addr': addrs['grid_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0x3EB}})
    m.add_stub({'name': 'CInfTileSet::SetResID', 'kind': 'code',
                'addr': addrs['srid_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'default': {'ret': 0}})
    # CResRef helpers: stack-local destinations on both sides -> shared
    # inline_ok callables that just model the 8-byte value flow.
    m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                'addr': addrs['rrz_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': _rr_zero,
                'inline_ok': True})
    m.add_stub({'name': 'CResRef::CResRef(char*)', 'kind': 'code',
                'addr': addrs['rrs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _rr_from_str,
                'inline_ok': True})
    m.add_stub({'name': 'CResRef::operator=(CResRef&)', 'kind': 'code',
                'addr': addrs['rre_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _rr_copy,
                'inline_ok': True})
    m.add_stub({'name': 'CResRef::operator=(BYTE*)', 'kind': 'code',
                'addr': addrs['rrb_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _rr_from_name,
                'inline_ok': True})
    m.add_stub({'name': 'CResRef::operator+=(CString const&)', 'kind': 'code',
                'addr': addrs['rrp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _rr_append_r,
                'inline_ok': True})
    return m
