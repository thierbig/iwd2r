"""0x4355F0 CBaldurMessage::OnMapWorldAnnounceStatus -- party-order cousin
of c4324e0, client-side only: bails 0 when the session is closed OR we
are the host (row 1 bails when NOT host -- inverted guard polarity).

exe (frozen listing, 0x4355F0):
  [g_pChitin+0x1032] == 0                     -> ret 0 (session closed)
  [g_pChitin+0x1033] == 1                     -> ret 0 (we host)
  dl   = pData[3]        bStart
  edi  = [pData+4]       nFacing
  ebx  = [pData+8]       nLeavingEdge
  esi  = [bchitin+0x1C9C]  m_pEngineWorldMap (ours: 0x1C98, ADR-0002 -4)
  eax  = [bchitin+0x3C4]   pActiveEngine
  cmp eax,esi; je 0x435676 (on-map)
  off-map, bStart==1:
    sete al   (edi == [chitin+0x104C] m_idLocalPlayer -- al only, the
               stale upper 24 bits of eax (the old pActiveEngine value)
               ride into the push: StartWorldMap's BOOLEAN 3rd arg must
               be masked 0xFF in the stub)
    StartWorldMap 0x69C2A0 (ecx=esi; push eax,ebx,1)
    SelectEngine via mov ecx,[bchitin+0x3C4]; mov edx,[ecx];
                    push esi; call [edx+0x2C]   (CBaldurEngine::SelectEngine)
    ret 1
  off-map, bStart!=1 (0x435672): cmp/je again -> not equal here -> ret 1,
    zero calls (bStart==0 does nothing off-map)
  on-map (0x435676):
    test dl,dl; push 0; mov ecx,esi
    bStart==0: StopWorldMap 0x69C9E0 (arg 0), SelectEngine([bchitin+0x1C88]
               m_pEngineWorld) via the same vcall, ret 1
    bStart!=0 (0x4356A3): StopWorldMap(0), sete dl
               (edi == [chitin+0x104C], same dirty-upper push),
               StartWorldMap(push edx,ebx,1), ret 1

ours (src/CMessage.cpp 6560): same shape.  Guards via accessors (exe
inlines) -> ours-only inline_ok GetSessionOpen/GetSessionHosting.  The
virtual SelectEngine dispatch is identical both sides, so the fixture
plants a fake vtable on the engine object and fills every slot with the
per-side SelectEngine address (exe 0x427990 frozen-literal, ours
resolved from the build map) and stubs the arrival address; the stub
stream then proves receiver (pActiveEngine) and arg (pWorldMap or
m_pEngineWorld) per branch.  Live ours offsets asserted against the exe
literals (pActiveEngine 0x3C4, m_idLocalPlayer 0x104C, m_pEngineWorld 0x1C88)
so a drifted header fails loudly instead of masking as a receiver DIFF.
Known layout divergence (ADR 0002 single-player-only): ours omits the exe's
m_pEngineMultiPlayer at 0x1C90, so ours' m_pEngineWorldMap compiles at
0x1C98 vs exe 0x1C9C (c438560/c42cda0 precedent) -- each side plants/reads
its own m_pEngineWorldMap offset, both resolving to the same world object.
"""
import struct
from pathlib import Path

EXE_CONN_EST = 0x1032     # CNetwork::m_bConnectionEstablished (dword byte)
EXE_IS_HOST = 0x1033      # CNetwork::m_bIsHost
EXE_ID_LOCAL_PLAYER = 0x104C  # CNetwork::m_idLocalPlayer (dword)
EXE_PACTIVE = 0x3C4       # CChitin::pActiveEngine
EXE_WM = 0x1C9C           # CBaldurChitin::m_pEngineWorldMap
EXE_EW = 0x1C88           # CBaldurChitin::m_pEngineWorld

EXE_SWM = 0x69C2A0        # CScreenWorldMap::StartWorldMap
EXE_SWM_STOP = 0x69C9E0   # CScreenWorldMap::StopWorldMap
EXE_SE = 0x427990         # CBaldurEngine::SelectEngine

ID_LOCAL_PLAYER = 0x00C0FFEE
EDGE = 2


CASE = {
    'name': 'CBaldurMessage::OnMapWorldAnnounceStatus',
    'short': 'BaldurMessage::OnMapWorldAnnounceStatus',
    'exe': 0x4355F0,
    'ours': 'CBaldurMessage::OnMapWorldAnnounceStatus',
    'convention': 'thiscall',
    # receiver is never read by either body; with this_class None there
    # is no field_map (c432050 rule)
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'swm_orig': EXE_SWM,
              'swm_ours': ('map', '?StartWorldMap@CScreenWorldMap@@QAEXHHE@Z'),
              'swm0_orig': EXE_SWM_STOP,
              'swm0_ours': ('map', '?StopWorldMap@CScreenWorldMap@@QAEXE@Z'),
              'se_orig': EXE_SE,
              'se_ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z'),
              'bchitin_orig': 0x8CF6DC,
              'bchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gchitin_orig': 0x8CF6D8,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
              'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ')},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(0x10)      # receiver sentinel (never read)
    chitin = blk_alloc(0x2000)  # gates 0x1032/0x1033, idLP 0x104C, act 0x3C4
    wm = blk_alloc(8)           # m_pEngineWorldMap (needs vtable: SE receiver)
    ew = blk_alloc(8)           # m_pEngineWorld (SelectEngine arg, never deref'd)
    eng = blk_alloc(8)          # off-map pActiveEngine (needs vtable)
    vt = blk_alloc(0x100)       # fake vtable -- every slot lands on the stub
    pdata = blk_alloc(12)       # wire buffer (arg 'ref')
    nmsgfrom = blk_alloc(4)
    dwsize = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('nMsgFrom', nmsgfrom, 4, 'val'),
                 ('pByteMessage', pdata, 12, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('nMsgFrom', 0, struct.pack('<i', 0x1002))
    m.set_arg('dwSize', 0, struct.pack('<I', 12))
    wire = bytearray(b'\x01\x02\x03')
    wire.append(inp['bStart'])
    wire += struct.pack('<i', ID_LOCAL_PLAYER if inp['match']
                        else ID_LOCAL_PLAYER + 1)
    wire += struct.pack('<I', EDGE)
    m.set_arg('pByteMessage', 0, bytes(wire))

    if side == 'orig':
        off_conn, off_host = EXE_CONN_EST, EXE_IS_HOST
        off_idlp, off_active = EXE_ID_LOCAL_PLAYER, EXE_PACTIVE
        off_wm, off_ew = EXE_WM, EXE_EW
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_conn = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        off_host = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        off_idlp = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_idLocalPlayer'))
        off_active = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        chitin_offs = layout.our_offsets(pdb, 'CBaldurChitin')
        off_wm = chitin_offs['m_pEngineWorldMap'][0]
        off_ew = chitin_offs['m_pEngineWorld'][0]
        assert off_conn == EXE_CONN_EST, \
            f'ours m_bConnectionEstablished drifted: {off_conn:#x}'
        assert off_host == EXE_IS_HOST, f'ours m_bIsHost drifted: {off_host:#x}'
        assert off_idlp == EXE_ID_LOCAL_PLAYER, \
            f'ours m_idLocalPlayer drifted: {off_idlp:#x}'
        assert off_active == EXE_PACTIVE, \
            f'ours pActiveEngine drifted: {off_active:#x}'
        # ADR 0002 (single-player-only): ours omits the exe's
        # m_pEngineMultiPlayer (0x1C90), so every compiled member from
        # m_pEngineSinglePlayer onward sits 4 lower than the exe
        # (c438560/c42cda0 precedent).  Each side's m_pEngineWorldMap is
        # planted at its own compiled offset below, so both sides read the
        # same world object; only the offset literal differs.
        assert off_wm == EXE_WM, \
            f'ours m_pEngineWorldMap != exe (field_1C90 filler, f010d1752): {off_wm:#x}'
        assert off_ew == EXE_EW, f'ours m_pEngineWorld drifted: {off_ew:#x}'

    # both chitin globals -> the same chitin blk (exe reads the gates and
    # pActiveEngine through whichever global it inlined; ours' accessor
    # receivers read g_pChitin/g_pBaldurChitin)
    m.uc.mem_write(addrs['bchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_conn, struct.pack('<B', inp['gso']))
    m.uc.mem_write(chitin + off_host, struct.pack('<B', inp['gsh']))
    m.uc.mem_write(chitin + off_idlp, struct.pack('<I', ID_LOCAL_PLAYER))
    active = wm if inp['onmap'] else eng
    m.uc.mem_write(chitin + off_active, struct.pack('<I', active))
    m.uc.mem_write(chitin + off_wm, struct.pack('<I', wm))
    m.uc.mem_write(chitin + off_ew, struct.pack('<I', ew))

    # fake vtable: every dword slot is the per-side SelectEngine address,
    # so the exe's call [edx+0x2C] and any ours-side slot choice both
    # arrive at the stub; receiver/arg in the stream carry the proof
    se_addr = addrs['se_' + side]
    for i in range(0, 0x100, 4):
        m.uc.mem_write(vt + i, struct.pack('<I', se_addr))
    m.uc.mem_write(eng + 0, struct.pack('<I', vt))
    m.uc.mem_write(wm + 0, struct.pack('<I', vt))

    # CScreenWorldMap::StartWorldMap(nEngineState, nLeavingEdge,
    # bInControl): the exe pushes its `sete al/dl` result with stale
    # upper 24 bits (eax/edx held the old pActiveEngine), ours pushes a
    # clean 0/1 -- mask the BOOLEAN arg to its byte.
    m.add_stub({'name': 'CScreenWorldMap::StartWorldMap', 'kind': 'code',
                'addr': addrs['swm_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0xFF],
                'default': {'ret': 0}})
    # StopWorldMap(bAreaClicked=FALSE) -- direct call in the on-map arms
    m.add_stub({'name': 'CScreenWorldMap::StopWorldMap', 'kind': 'code',
                'addr': addrs['swm0_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    # CBaldurEngine::SelectEngine(pEngine) -- virtual; receiver is
    # pActiveEngine (eng off-map, wm on-map), arg pWorldMap/m_pEngineWorld
    m.add_stub({'name': 'CBaldurEngine::SelectEngine', 'kind': 'code',
                'addr': se_addr, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines both guards' loads; ours calls the accessors --
        # ours-only stubs, inline_ok so the missing exe side does not
        # DIFF the stream; the rets still drive ours' branches (and if
        # this build inlined the accessor, the guard reads the planted
        # chitin bytes instead -- both paths land on the same decision)
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'rets': [inp['gsh']],
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'rets': [inp['gso']],
                    'inline_ok': True})
    return m


SETS = {
    # session closed -> ret 0, zero calls (gsh short-circuited on ours)
    'closed': {'gso': 0, 'gsh': 0, 'onmap': 0, 'bStart': 1, 'match': 1},
    # we host -> ret 0 even with the session open
    'host': {'gso': 1, 'gsh': 1, 'onmap': 0, 'bStart': 1, 'match': 1},
    # off-map, start, nFacing == idLocalPlayer -> SWM(1,edge,1)+SE(wm)
    'offmap-start': {'gso': 1, 'gsh': 0, 'onmap': 0, 'bStart': 1,
                     'match': 1},
    # off-map, start, other player facing -> SWM(1,edge,0)+SE(wm)
    'offmap-nomatch': {'gso': 1, 'gsh': 0, 'onmap': 0, 'bStart': 1,
                       'match': 0},
    # off-map, bStart 0 -> ret 1 with zero calls (only the je-side runs)
    'offmap-stop': {'gso': 1, 'gsh': 0, 'onmap': 0, 'bStart': 0,
                    'match': 1},
    # on-map, stop -> StWM(0) + SE(m_pEngineWorld)
    'onmap-stop': {'gso': 1, 'gsh': 0, 'onmap': 1, 'bStart': 0,
                   'match': 1},
    # on-map, restart -> StWM(0) + SWM(1,edge,1), no SE
    'onmap-restart': {'gso': 1, 'gsh': 0, 'onmap': 1, 'bStart': 1,
                      'match': 1},
}
