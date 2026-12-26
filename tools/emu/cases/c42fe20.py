"""0x42FE20 CBaldurMessage::ObjectAdd(LONG, BYTE, BYTE*, DWORD).

Guaranteed OBJECT_ADD broadcast: guard (session open, not reentrant),
GetShare the localObjectID with a SHARED/DENIED retry, read the remote
ids, build one message (PLAYER_ID + LONG + BYTE + DWORD + payload) and
SendSpecificMessage it, then destroy the buffer.

FIX (this commit): ours' post-CreateBuffer check was inverted
(`pByteMessage != NULL` returned FALSE on success); the exe bails on
NULL and proceeds on success (0x42ff04 `test ebx,ebx` /
0x42ff06 `je` FALSE-tail).  Fixed to `== NULL` citing those bytes; no
NOTE/DEVIATION comment existed at the site.

Waivers:
1. Session guard -- exe inlines the byte test ([chitin+0x1032] at
   0x42fe36-0x42fe42); ours calls the real one-liner
   ?GetSessionOpen@CNetwork@@QAEEXZ.  ours-only inline_ok stub,
   scripted ret = the planted byte (c42cff0/c42f390 doctrine).
2. Game/array folds -- exe folds mov eax,[bc+0x1c54] (0x42fe5a-60) and
   lea ecx,[eax+0x372c] (0x42fe7c); ours calls GetObjectGame /
   GetObjectArray.  ours-only inline_ok stubs, scripted rets = the
   planted game / game+0x372c; both offsets asserted live in build().
3. GetShare -- RECORDED both sides (0x599a50 /
   ?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z): index,
   INFINITE timeout compared; threadNum compared at BYTE width 0xFF
   because ours' VC6 codegen loads the THREAD_ASYNCH byte with
   mov cl,byte ptr [0xc6eb6f] into a stale ECX and pushes the whole
   dword (ours 0x68b902/0x68b90e -- dead high 3 bytes), while the exe
   pushes a clean 0; the raw &pObject slot (idx3) is a per-side stack
   home (exe lea [ebp-0x10], ours lea [ebp-0x10] at 0x68b908) and is
   skipped (mask 0) -- the same pObject pointer value reaches both
   sides' subsequent pobj+0x62/+0x66 reads via rets_writes.
   Scripted rets drive the retry loop (SUCCESS=0 / SHARED=4 /
   DENIED=5: exe baked [0x85186c/70/71], ours
   src/CGameObjectArray.cpp:11/23/26); rets_writes plants the same
   pObject pointer through the out-arg (exe's real GetShare stores
   *ptr, 0x599a9f).  On rc!=SUCCESS both sides exit FALSE with no
   ReleaseShare/send.
4. ReleaseShare -- RECORDED both sides (0x599e70 /
   ?ReleaseShare@CGameObjectArray@@QAEEHEI@Z), args compared
   (threadNum masked 0xFF), BYTE ret default 0.
5. Buffer alloc/destroy -- exe inlines CreateBuffer as the threshold
   cmp ebp,[0x8abe0c] (0x4000) + operator new 0x7fc95b, and
   DestroyBuffer as cmp ebx,0x8d8fe4 + operator delete 0x7fc984;
   ours' static inline CreateBuffer/DestroyBuffer (src/CMessage.cpp:
   57/64) compile to operator new ??_U@YAPAXI@Z / delete[]
   ??_V@YAXPAX@Z directly.  operator new stubbed bump_new BOTH sides
   (hidden, zeroed, identical addresses); operator delete free
   inline_ok (exe nargs 1 / ours 2 raw).  dwSize = 13+0x4000 = 0x400d
   > 0x4000 forces the new arm in every set; the STATICBUFFER arm is
   not exercised (c42d070 waiver 5).
6. Payload copy -- exe inline rep movsd/movsb (0x42ff21-38, skipped
   when size==0); ours CRT _memcpy: ours-only stub action='copy'
   inline_ok; buffer bytes compared via final state.
7. CString temp -- exe constructs the empty-string temp via
   CString_Construct 0x7fcc88 with literal 0x8c5cf8 (0x42ff3a-42) and
   dtors it at 0x42ff88-94; ours ??0CString@@QAE@PBD@Z /
   ??1CString@@QAE@XZ.  Ctor = callable action planting an empty
   shared buffer (nothing reads it); ~CString inline_ok, receiver
   masked, both sides.
8. SendSpecificMessage -- RECORDED both sides (0x7a84f0 /
   ?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z; exe
   callee-pops 24, proven by the dtor lea arithmetic at 0x42ff88):
   type/subtype/flags/size compared, CString& and payload pointer
   masked.  Constants: exe reads baked [0x84cf98]=79,
   [0x84cf99]=65, flags [0x85e664]|[0x85e660]=0x300 (0x42ff48-4e);
   ours MSG_TYPE_OBJECT=79 (src/CMessage.cpp:644),
   MSG_SUBTYPE_OBJECT_ADD=65 (:647), SEND_GUARANTEED 0x200 |
   SEND_ALL_PLAYERS 0x100 (src/CNetwork.cpp:65/68).  exe baked bytes
   verified with pefile.
9. Expected verdict -- the three sets that reach the buffer build land
   EQUAL(state) (exe dword-granular rep movs vs ours' stub chunk
   writes; final memory identical); the guard-exit sets write nothing
   and land EQUAL.
"""
import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BC = 0x8CF6DC              # g_pBaldurChitin
EXE_NET_REL = 0x952              # chitin fold: cNetwork
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_MPOBJ = 0x1C54               # CBaldurChitin fold: m_pObjectGame
EXE_OBJARR = 0x372C              # CInfGame fold: m_cObjectArray
EXE_GO_PID = 0x62                # CGameObject m_remotePlayerID
EXE_GO_OID = 0x66                # CGameObject m_remoteObjectID
EXE_GS = 0x599A50                # CGameObjectArray::GetShare
EXE_RS = 0x599E70                # CGameObjectArray::ReleaseShare
EXE_NEW = 0x7FC95B               # operator new
EXE_DEL = 0x7FC984               # operator delete
EXE_CTS = 0x7FCC88               # CString_Construct(LPCTSTR)
EXE_CTD = 0x7FCC1A               # CString::~CString
EXE_SSM = 0x7A84F0               # CNetwork::SendSpecificMessage

CASE = {
    'name': 'c42fe20',
    'short': 'CBaldurMessage::ObjectAdd',
    'exe': 0x42FE20,
    'ours': ('map', '?ObjectAdd@CBaldurMessage@@QAEHHEPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',            # BOOL: mov eax,1 / xor eax,eax tails
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bc_orig': EXE_G_BC,
        'bc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gs_orig': EXE_GS,
        'gs_ours': ('map', '?GetShare@CGameObjectArray'
                            '@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': EXE_RS,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork'
                            '@@QAEEABVCString@@IEEPAXI@Z'),
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_orig': EXE_DEL,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'cts_orig': EXE_CTS,
        'cts_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd_orig': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin'
                            '@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame'
                            '@@QAEPAVCGameObjectArray@@XZ'),
        'memcpy_ours': ('map', '_memcpy'),
    },
}

# open = cNetwork.m_bConnectionEstablished; inadd = this->m_bInOnObjectAdd;
# rc = scripted GetShare rets in call order; size = dwObjectDataSize
# (13+size > 0x4000 keeps every set on the operator-new arm).
W = dict(open=1, inadd=0, rc=[0], size=0x4000)
SETS = {
    'new-arm-send':    dict(W),                    # full send + destroy
    'session-closed':  dict(W, open=0),            # guard -> FALSE
    'reentry-guard':   dict(W, inadd=1),           # guard -> FALSE
    'shared-retry':    dict(W, rc=[4, 0]),         # retry once, then send
    'denied-then-fail': dict(W, rc=[5, 3]),        # DENIED retry, BAD rc
                                                   # -> FALSE, no send
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # ours-side offsets, read live (never literal): the exe offsets above
    # are listing literals; ours' must fold to the same guard byte, game
    # and array addresses and object-id fields.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        conn = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + conn['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel == EXE_NET_REL
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_MPOBJ
        ig = layout.our_offsets(pdb, 'CInfGame')
        assert ig['m_cObjectArray'][0] == EXE_OBJARR
        go = layout.our_offsets(pdb, 'CGameObject')
        assert go['m_remotePlayerID'][0] == EXE_GO_PID
        assert go['m_remoteObjectID'][0] == EXE_GO_OID
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        assert bm['m_bInOnObjectAdd'][0] == 0

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1100)     # spans cNetwork (+0x952) and the guard
    bc = blk_alloc(0x1d00)         # spans m_pObjectGame (+0x1c54)
    game = blk_alloc(0x40)         # only folded/pointed at, never read
    pobj = blk_alloc(0x80)         # the shared CGameObject: remote ids
    data = blk_alloc(0x4000)       # payload source
    csbuf = blk_alloc(0x10)        # empty CString: header + NUL
    b_id = blk_alloc(4)            # localObjectID cell
    b_ot = blk_alloc(4)            # nObjectType cell (exe reads the low byte)
    b_size = blk_alloc(4)          # dwObjectDataSize cell
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('localObjectID', b_id, 4, 'val'),
                 ('nObjectType', b_ot, 4, 'val'),
                 ('pObjectData', data, 4, 'ref'),
                 ('dwObjectDataSize', b_size, 4, 'val')])
    # val cells are read when the arg is pushed, so planting after
    # Machine construction is fine (c42f390 set_arg doctrine).
    m.uc.mem_write(this, bytes([inp['inadd']]) + b'\x00' * 0xf)
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['open']]))
    m.uc.mem_write(bc + EXE_MPOBJ, pack('<I', game))
    m.uc.mem_write(pobj + EXE_GO_PID, pack('<I', 0x11111111))
    m.uc.mem_write(pobj + EXE_GO_OID, pack('<I', 0x22222222))
    m.uc.mem_write(data, bytes((i * 7 + 3) & 0xff for i in range(0x4000)))
    m.uc.mem_write(csbuf, pack('<II', 0, 0) + b'\x00')
    m.uc.mem_write(b_id, pack('<I', 0x2A))
    m.uc.mem_write(b_ot, pack('<I', 3))
    m.uc.mem_write(b_size, pack('<I', inp['size']))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['bc_' + side], pack('<I', bc))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def cts(mach, raw):            # CString(LPCTSTR): point at the empty buf
        mach.uc.mem_write(raw[0], pack('<I', csbuf + 8))
        return csbuf + 8, None

    if side == 'ours':
        # guard/fold one-liners the exe inlines (waivers 1-2)
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['open']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['gog_ours'], 'thiscall',
             0, 0, default={'ret': game}, inline_ok=True)
        stub('CInfGame::GetObjectArray', addrs['goa_ours'], 'thiscall',
             0, 0, default={'ret': game + EXE_OBJARR}, inline_ok=True)
        # exe runs the payload copy inline (rep movs, waiver 6)
        stub('_memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             action='copy', inline_ok=True)

    # allocator + destroy (waiver 5)
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         action='bump_new')
    stub('operator delete', addrs['del_' + side], 'cdecl',
         1 if side == 'orig' else 2, 0, action='free', inline_ok=True)

    # CString temp mechanics (waiver 7)
    stub('CString::CString', addrs['cts_' + side], 'thiscall', 1, 4,
         action=cts, inline_ok=True)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)

    # object-array share management, RECORDED (waivers 3-4): the rets
    # script IS the flip (retry loop + FALSE exit vs straight success).
    stub('CGameObjectArray::GetShare', addrs['gs_' + side], 'thiscall',
         4, 16, arg_masks=[0, None, 0xFF, 0, None],
         rets=list(inp['rc']),
         rets_writes=[[(2, [pobj])] for _ in inp['rc']])
    stub('CGameObjectArray::ReleaseShare', addrs['rs_' + side], 'thiscall',
         3, 12, arg_masks=[0, None, 0xFF, None], default={'ret': 0})

    # the broadcast, RECORDED (waiver 8): type/subtype/flags/size are the
    # compared constants; the CString& and payload pointers are per-side.
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side],
         'thiscall', 6, 24, arg_masks=[0, 0, None, None, None, 0, None],
         default={'ret': 0})
    return m
