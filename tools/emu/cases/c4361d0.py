"""0x4361D0 CBaldurMessage::OnMapWorldRevealArea(nMsgFrom, pData, dwSize)
-> BOOLEAN.

The host->client world-map reveal handler (survey 121; ours
src/CMessage.cpp:6755, evidence docs/evidence/4361D0.md).  Both sides:

    session guard ([g_pChitin]+0x1032) false -> FALSE;
    len    = pData[3];                       (exe index from image dword
                                              [0x85E670] == 3, asserted)
    wireBuf = pData[4 .. 4+len);             (exe: 9-byte stack buf zeroed
                                              then UNBOUNDED rep movsd/movsb
                                              copy -- len >= 9 smashes the
                                              frame, UB, undriven; ours: 8
                                              bytes zero-init + the P4-10
                                              bounded memcpy clamp, len < 8
                                              ? len : 8 -- inert for every
                                              driven len <= 8)
    pWorldMap = GetObjectGame()->GetWorldMap(sArea);
    pWorldMap->EnableArea(pWorldMap->sub_55A3A0(), resRef, TRUE);
    return TRUE.

Order divergence around the string machinery (the waived one in
docs/evidence/4361D0.md front matter, compiler shape only): the exe builds
the CString temp FIRST (in-place in the pushed arg slot, empty-string
static [0x8c1758] as m_pchData, then operator= 0x7fcd57 from &wireBuf) and
the CResRef SECOND (ctor 0x78a9d0 from &wireBuf right before EnableArea);
ours builds CResRef first, then CopyToString into a default-ctored CString.
Both orders read the SAME zeroed wire bytes; both sides' temp machinery is
stubbed inline_ok so the compared streams reduce to the four recorded
calls.

Stub plan -- identical stub NAME per side so the recorded call streams
compare.  RECORDED (the semantic observables):
  CBaldurChitin::GetObjectGame (exe 0x40cb10 / ours ILT): receiver is the
    same planted chitin blob both sides, ret scripted = game blob.
  CInfGame::GetWorldMap (exe 0x5c78f0 / ours map): receiver = game blob
    compared; the by-value CString arg is a per-side representation
    pointer (exe VC6 16-byte temp built in the arg slot vs ours pointer to
    a 24-byte std::string copy) -- masked, VC6-TString-vs-std::string
    precedent; ret scripted = world blob.
  CWorldMap::sub_55A3A0 (exe 0x55a3a0 / ours map): 0 args, receiver =
    world blob compared, ret scripted IDX -- the EnableArea-arg0 pin.
  CWorldMap::EnableArea (exe 0x55a320 / ours map): receiver = world blob
    and bEnable == 1 compared; nMap == the scripted sub_55A3A0 ret
    compared (pins sub ran first and its result feeds EnableArea); the
    const CResRef& arg masked (per-side stack local holding the same
    8 wire bytes -- c4337d0 waiver-8 precedent: per-side stack content is
    excluded by default; the wire bytes themselves are planted in the
    pData blob and the copy fidelity of the CResRef/CopyToString
    machinery was observed directly in c431ca0's static-buffer case).
Inline_ok mechanical stubs (hidden from both streams):
  ours-only: CNetwork::GetSessionOpen (exe tests the planted byte inline
    at 0x4361d5; ours calls the real accessor -- c436d40 pattern, ret
    scripted from the SAME planted byte), the vcruntime140 IAT memcpy
    (ours' P4-10 clamped copy; exe inlines rep movsd/movsb) and memset
    (ours' MakeUpper NUL-exit tail calls CRT memset(buf+len+1, 0, 7-len)
    through the IAT thunk 0xbc34b9 -> slot 0x102fa28 -- 0x61000000-region
    magics collide with the bound vcruntime140 slots, harmless because
    the write is idempotent; action 'fill' NOT 'copy': memset's ABI is
    (dst, val, n) and the copy handler would mem_read(src=val=0) --
    exe pads inline), CString default ctor / copy ctor (builds
    GetWorldMap's by-value temp) / CopyToString (ours' CResRef->CString
    order; CopyToString writes the fake CString data pointer through its
    out-param -- the c511640/c4369e0 idiom) and CString dtor.
  exe-only: CString::operator= 0x7fcd57 (the exe's CString-first order).
  Real on both sides (no stub): ours' CResRef ctor from the zero-init
    stack buffer -- the ctor itself + helper 0x6ebdc0 + the MakeUpper
    loop 0x6ec270 are bounded stack traffic over the zeroed wire bytes,
    deterministic for every driven len; only MakeUpper's NUL-exit memset
    is stubbed (len == 8 exits via pop esi/ret at 0x6ec290 and skips it).
    The exe's CResRef ctor 0x78a9d0 runs real the same way (its side ran
    clean on every set, incl. len 0/8, so its padding never touches an
    import).  The exe dtors its temp inside the stubbed GetWorldMap,
    ours dtors sAreaName at scope end -- both hidden.

Never reached (no stubs): the allocators behind both string machineries,
both NULL-bail arms (none), ours' /GS cookie check (real cmp-only code
over the intact cookie -- no stub, c42adf0 lesson).

Plants (c436d40 pattern): g_pChitin AND g_pBaldurChitin -> the same
chitin blob (0x2000, spans 0x1032 and 0x1c54); session byte at 0x1032
(same offset both sides -- asserted live via CChitin::cNetwork +
CNetwork::m_bConnectionEstablished) and game pointer at chitin+0x1c54
(asserted live vs CBaldurChitin::m_pObjectGame).  pData blob 0x10:
[3] = len, [4 .. 4+len) = the resref chars, zero elsewhere; len <= 8 in
every set (len >= 9 is the exe's unbounded-copy UB, undriven).

Expected verdict EQUAL on every set: neither side writes a compared lane
(all copies land on the dropped stack lane, every callee stubbed to
ret-only), the recorded streams reduce to [GetObjectGame, GetWorldMap,
sub_55A3A0, EnableArea] (a prefix for the closed-session bail) and the
u8 return matches.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_LEN_IDX = 0x85E670           # image dword: the pData index of the len byte
EXE_GETOBJ = 0x40CB10            # CBaldurChitin::GetObjectGame
EXE_GETWMAP = 0x5C78F0           # CInfGame::GetWorldMap
EXE_SUB = 0x55A3A0               # CWorldMap::sub_55A3A0
EXE_ENABLE = 0x55A320            # CWorldMap::EnableArea
EXE_OPEQ = 0x7FCD57              # CString::operator= (exe's CString-first order)

CASE = {
    'name': 'CBaldurMessage::OnMapWorldRevealArea',
    'short': 'world-map reveal: session guard, wire resref copy, then '
             'GetWorldMap -> EnableArea(idx, resRef, TRUE)',
    'exe': 0x4361D0,
    'ours': ('map', '?OnMapWorldRevealArea@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_orig': EXE_GETOBJ,
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gwmap_orig': EXE_GETWMAP,
        'gwmap_ours': ('map',
                       '?GetWorldMap@CInfGame@@QAEPAVCWorldMap@@VCString@@@Z'),
        'sub_orig': EXE_SUB,
        'sub_ours': ('map', '?sub_55A3A0@CWorldMap@@QAEIXZ'),
        'enable_orig': EXE_ENABLE,
        'enable_ours': ('map',
                        '?EnableArea@CWorldMap@@QAEXIABVCResRef@@H@Z'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'ctrcopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'memsetiat_ours': ('import', 'memset'),
        # exe-only mechanical call (the exe's CString-first order)
        'opeq_orig': 0x7FCD57,   # CString::operator= from &wireBuf
    },
}

IDX = 0x27                      # scripted sub_55A3A0 ret -> EnableArea nMap

W = dict(session=1, resref='AR1000', nmsg=2)
SETS = {
    'reveal':       dict(W),                      # len 4, full happy path
    'reveal-8':     dict(W, resref='MAXRESRF'),   # len 8, the clamp boundary
    'reveal-0':     dict(W, resref=''),           # len 0, empty wire name
    'session-closed': dict(W, session=0),         # first guard -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    resref = inp['resref'].encode('ascii')
    assert len(resref) <= 8                # len >= 9 is the exe UB, undriven

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1032 and 0x1c54
    game = blk_alloc(0x5000)
    world = blk_alloc(0x300)
    pdata = blk_alloc(0x10)      # [3] = len, [4..] = resref chars
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    strb = blk_alloc(0x20)       # fake CStringData + chars (CopyToString idiom)
    data_ptr = strb + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pData', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<I', inp['nmsg']))
    m.set_arg('dwSize', 0, pack('<I', 0x10))     # never read by either side

    # ours-side offsets, read live (never literal)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME

    # plants
    m.set_arg('pData', 0, pack('<I', pdata))
    m.uc.mem_write(pdata + 3, bytes([len(resref)]))
    m.uc.mem_write(pdata + 4, resref.ljust(8, b'\0'))
    # fake CStringData: [ptr-8] = length, chars at ptr (nothing reads the
    # length here -- GetWorldMap is stubbed -- but the idiom keeps the fake
    # CString coherent for ours' inline copy machinery)
    m.uc.mem_write(data_ptr - 8, pack('<i', len(resref)))
    m.uc.mem_write(data_ptr, resref)
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    if side == 'orig':
        assert m.uc.mem_read(EXE_LEN_IDX, 4) == pack('<I', 3)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs these INLINE (byte test
        # at 0x4361d5, rep movsd/movsb copy at 0x436228, zero-stores at
        # 0x436200).  c436d40 pattern: scripted rets come from the SAME
        # planted bytes that drive the exe's inline tests.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        # ours' memcpy/memset go through the vcruntime140 IAT (call ->
        # jmp [slot]); the exe inlines rep movsd/movsb and zero-stores
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy', 'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memsetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill', 'inline_ok': True})
        # ours' CResRef->CString order: default ctor + CopyToString (fake
        # data pointer through the out-param, c511640/c4369e0 idiom) + the
        # copy ctor that builds GetWorldMap's by-value CString temp
        # (ILT 0x4141f0 -> 0x8facb0; its real body would read sAreaName's
        # 24-byte std::string state, which no stub initializes -- masked
        # args mean the temp's content is free) + dtor
        stub('CString::CString', addrs['ctordef_ours'], 'thiscall',
             0, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)
        stub('CString::CString(copy)', addrs['ctrcopy_ours'], 'thiscall',
             1, 4, arg_masks=[0, 0], default={'ret': 0}, inline_ok=True)
        stub('CResRef::CopyToString', addrs['cts_ours'], 'thiscall',
             1, 4, arg_masks=[0, 0],
             default={'writes': [(0, [data_ptr])], 'ret': 0}, inline_ok=True)
        stub('CString::~CString', addrs['dtor_ours'], 'thiscall',
             0, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)
    else:
        # the exe's CString-first order: the temp is built in the arg slot
        # (empty-string static 0x8c1758) then assigned from &wireBuf
        stub('CString::operator=', EXE_OPEQ, 'thiscall',
             1, 4, arg_masks=[0, 0], default={'ret': 0}, inline_ok=True)
        # (the exe's CResRef ctor 0x78a9d0 runs REAL -- raw copy over the
        # zeroed wire buffer, stack writes only)

    # THE recorded call chain -- identical names both sides:
    # GetObjectGame -> GetWorldMap -> sub_55A3A0 -> EnableArea(TRUE)
    stub('CBaldurChitin::GetObjectGame', addrs['getobj_' + side],
         'thiscall', 0, 0, default={'ret': game})
    stub('CInfGame::GetWorldMap', addrs['gwmap_' + side], 'thiscall',
         1, 4, arg_masks=[None, 0],       # per-side CString representation
         default={'ret': world})
    stub('CWorldMap::sub_55A3A0', addrs['sub_' + side], 'thiscall',
         0, 0, default={'ret': IDX})
    stub('CWorldMap::EnableArea', addrs['enable_' + side], 'thiscall',
         3, 12, arg_masks=[None, None, 0, None],   # &CResRef per-side frame
         default={'ret': 0})
    return m
