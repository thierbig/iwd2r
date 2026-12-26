"""0x42BEB0 CBaldurMessage::SendGoreRequirementToServer(DWORD nGore,
DWORD nGoreOption) (thiscall, 2 stack args, callee pops 8, returns
BOOL in EAX).

Evidence docs/evidence/42BEB0.md (built here); task-225 row 11 (39
lines).  Clone of the c42bc00 (SendCharacterReadyToServer) shape: row
11 forwards both DWORD args STRAIGHT INTO the payload (no name
lookup), so the only COMPARED callee is CNetwork::SendSpecificMessage.

Exe body 0x42beb0..0x42bff8 (SEH frame push -1 / push 0x808708 /
fs:0; push ecx is the temp CString slot).  Guards: inlined
GetSessionOpen `mov cl,[eax+0x1032] / test` je 0x42bfd6 and
GetSessionHosting `mov cl,[eax+0x1033] / cmp 1` je 0x42bfd6 -- the
single shared FALSE exit 0x42bfd6 runs the same epilogue as success
(~CString, fs:0 unlink) but ends `xor eax,eax / ret 8` (0x42bfeb,
full-EAX write -> u32 safe).  Then the exe INLINES
CNetwork::GetHostPlayerName (src/CNetwork.cpp:2856 shape): `mov
ecx,[eax+0x10e0]` (m_nHostPlayer) / cmp -1 -- no-host arm calls
0x7fcd57 (CString::operator=(LPCTSTR), source "" literal ds:0x8c5cf8),
host arm calls 0x7fcd07 (CString::operator=(const CString&), source
&m_psPlayerName[hidx] at chitin+0x1088+hidx*4).  Then `push
0x8c5cf8 / push [temp.m_pchData] / call 0x7e7a54` -- CRT strcmp
(cdecl, `add esp,8`), i.e. `sHostName == ""`; `test eax,eax / je
0x42bfd6`: empty host name exits.  CreateBuffer is INLINED: `cmp
ds:[0x8abe0c],8 / jb 0x42bf50` -- the image initializer at 0x8abe0c
already holds 0x4000 (verified via pefile), so 8 always takes the
STATICBUFFER arm: `mov esi,0x8d8fe4`.  Payload (0x42bf60): `mov
eax,[esp+0x18]` (nGore) -> `mov [esi],eax` and `mov ecx,[esp+0x1c]`
(nGoreOption) -> `mov [esi+4],ecx` -- two DWORDs (dwSize = 8 = 3 hdr
+ 4 + 4) written into the image .bdata STATICBUFFER, outside every
compared lane.  CNetwork::SendSpecificMessage 0x7a84f0 (call site
0x42bf98): push 8 (dwSize) / push esi (pMessage) / push dl
ds:[0x84cf87] (MSG_SUBTYPE_MPSETTINGS_GORE_LEVEL = 54 = 0x36,
verified via pefile == ours src/CMessage.cpp:598) / push al
ds:[0x84cf7a] (MSG_TYPE_MPSETTINGS = 0x4D = 77) / push ecx
ds:[0x85e664] (SEND_GUARANTEED = 0x200) / push &temp / lea
ecx,[eax+0x952] -- thiscall, 6 stack args, callee pops 0x18.
Conditional free (cmp 0x42bf9d / call 0x42bfa6): `cmp
esi,0x8d8fe4 / je skip` -- static
buffer is never freed (matches ours' DestroyBuffer
`if (pBuffer != STATICBUFFER)` no-op).  Success path: ~CString
0x7fcc1a, fs:0 unlink, `mov eax,1` (0x42bfbf), `ret 8` -- TRUE.

Ours (src/CMessage.cpp:1762, decl src/CMessage.h:336 `BOOL
SendGoreRequirementToServer(DWORD nGore, DWORD nGoreOption)` -- both
args DWORD -> mangle QAEHII@Z; same shape): same two guards as calls,
GetHostPlayerName as a call (ours' void out-param form
?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z -- absorbed),
`sHostName == ""` via compat CStringCompare, CreateBuffer(dwSize=8)
inline helper taking the STATICBUFFER arm (len 8 <= 0x4000 ->
?STATICBUFFER@@3PAEA, no heap), hand payload writes nGore@+0 (DWORD)
/ nGoreOption@+4 (DWORD) into the image .data STATICBUFFER,
SendSpecificMessage call with MSG_TYPE_MPSETTINGS (77) /
MSG_SUBTYPE_MPSETTINGS_GORE_LEVEL (54) / SEND_GUARANTEED, DestroyBuffer
no-op, scope-end ~CString, return TRUE.  No src change needed: ours
already matches the exe on every path.

Divergences, all absorbed by the stub net (c42bc00 patterns): (1) exe
INLINES the two session guards + GetHostPlayerName while ours CALLS
all three -- ours-only absorbed stubs, per-set rets carrying the same
guard bytes / host-name outcome the exe computes from the planted
chitin block; (2) the exe expands `sHostName == ""` to CRT strcmp
0x7e7a54 while ours calls compat CStringCompare -- the temp's
m_pchData is stub-built on both sides (the op= assignment stubs write
nothing), so the comparison CANNOT run real code; stub BOTH sides
with the same per-set ret (scmp) carrying the branch outcome
symmetrically; (3) ours CALLS its CString default ctor
(??0CString@@QAE@XZ) for the sHostName local while the exe inlines it
-- ours-only absorbed stub retting PTEMP (0x10030000, parked slot
inside the emulated stack region, c41dfe0 trick) so both sides' SSM
CString& lanes normalize to STACK* (exe passes the temp's LEA); (4)
CreateBuffer/DestroyBuffer: static arm on both sides by construction
(exe image init [0x8abe0c]=0x4000 >= 8; ours len 8 <= 0x4000) -- no
alloc/free stubs; (5) the pMessage SSM lane: exe sends its image
STATICBUFFER 0x8d8fe4, ours its own ?STATICBUFFER@@3PAEA -- two
DIFFERENT image-relative addresses that can never match -- suppressed
with arg_masks 0 on that lane (machine.py: mask 0 legal, both sides
normalize to 0x00000000, Task 168 pattern).

Constants cross-checked against exe .data via pefile and our statics:
MSG_TYPE_MPSETTINGS ds:[0x84cf7a] = 0x4D == ours 77
(src/CMessage.cpp:559), MSG_SUBTYPE_MPSETTINGS_GORE_LEVEL
ds:[0x84cf87] = 0x36 = 54 == ours 54 (src/CMessage.cpp:598),
SEND_GUARANTEED ds:[0x85e664] = 0x200 == ours 0x200, [0x8abe0c] init
= 0x4000 == STATICBUFFERSIZE, [0x8c1758] = 0x8c176c (the global
empty-string init for the temp CString) -- they ride the compared
SendSpecificMessage record as pushed values, no stubs.

Stub net: COMPARED, same rec name both sides --
CNetwork::SendSpecificMessage (exe 0x7a84f0 / ours map
QAEEABVCString@@IEEPAXI@Z, thiscall 6 args pop 0x18, arg_masks
[None]*5+[0,None] killing the pMessage lane, ret 1) -- so the
full-path call stream (names, receiver chitin+0x952, flags,
type/subtype bytes 0x4D/0x36, dwSize 8, STACK* sHostName) and the ret
are the measured surface.  ABSORBED (inline_ok): ours-only
GetSessionOpen / GetSessionHosting / GetHostPlayerName /
CStringCompare / default CString ctor with per-set rets, exe-side
operator=(LPCTSTR) 0x7fcd57 + operator=(const CString&) 0x7fcd07 +
strcmp 0x7e7a54 (per-set ret), both-side ~CString.

Fixture: this = blk_alloc(0xF8) zero-filled (only rides as receiver);
chitin = blk_alloc(0x1100) planted into the g_pChitin slot on BOTH
sides (exe literal 0x8CF6D8 / ours map ?g_pChitin@@3PAVCChitin@@A)
with [chitin+0x1032] = so, [chitin+0x1033] = sh, [chitin+0x10e0] =
hidx (0xFFFFFFFF for no_host); the CString blob (12-byte header +
chars) is planted for the temp's m_pchData (only the bytes would ever
be read -- strcmp is stubbed); nGore and nGoreOption ride 4-byte
'val' cells (planted AFTER Machine -- __init__ zeroes arg blocks),
SAME addresses both sides via the BLK_PTR reset.

Sets (5) -- the guard matrix plus the send arm and its empty-name
mirror:
closed           so=0 sh=0 hidx=-1 scmp=0 -> FALSE at guard 1
hosting          so=1 sh=1 hidx=-1 scmp=0 -> FALSE at guard 2
no_host          so=1 sh=0 hidx=-1 scmp=0 -> FALSE at the ""-name
                                            guard (exe no-host op= arm)
send             so=1 sh=0 hidx=2  scmp=1 -> full path, SSM sent with
                                            (nGore=2, nGoreOption=1,
                                            dwSize 8), returns TRUE
send_empty_name  so=1 sh=0 hidx=2  scmp=0 -> FALSE at the ""-name
                                            guard (exe host op= arm)

Expected verdict EQUAL per set: compared lane is the target return
(FALSE/FALSE/.../TRUE per set) and the compared call stream; strcmp,
the op= temps, the SEH frame and fs:0 unlink live outside the
compared lanes.
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033, net=0x952,
               host_player=0x10E0)
HDR_LEN = 12  # VC6 CStringData: nRefs/nDataLength/nAllocLength
# parked sHostName temp-CString slot INSIDE the emulated stack region
# (c41dfe0 trick): the exe inlines the default ctor and passes the
# temp's LEA (STACK*); ours calls the ctor and its RelWithDebInfo
# codegen reuses the ctor stub's eax -- returning this slot keeps both
# call lanes 'STACK*'.
PTEMP = 0x10030000

CASE = {
    'name': 'CBaldurMessage::SendGoreRequirementToServer',
    'short': 'CBaldurMessage SendGoreRequirementToServer',
    'exe': 0x42BEB0,
    'ours': ('map', '?SendGoreRequirementToServer@CBaldurMessage'
                    '@@QAEHII@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gsessopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsesshost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'ghostname_ours': ('map', '?GetHostPlayerName@CNetwork'
                                  '@@QAEXAAVCString@@@Z'),
        'csdctor_ours': ('map', '??0CString@@QAE@XZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'strcmp_orig': 0x7E7A54,
        'strcmpc_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'opassign_lpctstr_orig': 0x7FCD57,
        'opassign_ref_orig': 0x7FCD07,
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork'
                            '@@QAEEABVCString@@IEEPAXI@Z'),
    },
    'returns': 'u32',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    exe = side == 'orig'

    # allocate ALL plants before the Machine so both sides get identical
    # addresses (BLK_PTR reset above); the writes land after __init__.
    chitin = blk_alloc(0x1100)
    this = blk_alloc(CASE['this_size'])
    chars = inp.get('name', 'HOST').encode() + b'\0'
    blob = blk_alloc(HDR_LEN + 16)
    gcell = blk_alloc(4)
    ocell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('nGore', gcell, 4, 'val'),
                 ('nGoreOption', ocell, 4, 'val')])

    m.uc.mem_write(this, bytes(CASE['this_size']))
    # the planted CString blob for the temp (strcmp is stubbed, so only
    # the m_pchData lane value matters -- see PTEMP)
    m.uc.mem_write(blob, struct.pack('<iii', -1, len(chars), 15))
    m.uc.mem_write(blob + HDR_LEN, chars)
    m.uc.mem_write(gcell, struct.pack('<I', inp.get('gore', 2)))
    m.uc.mem_write(ocell, struct.pack('<I', inp.get('gopt', 1)))
    m.uc.mem_write(PTEMP, struct.pack('<I', blob + HDR_LEN))
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(chitin + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    # exe's INLINED GetHostPlayerName reads m_nHostPlayer here (-1 arm
    # vs host arm); ours' GetHostPlayerName call is a stub either way
    hidx = inp.get('hidx', -1)
    m.uc.mem_write(chitin + EXE_OFF['host_player'],
                   struct.pack('<i', hidx))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0,
             masks=None):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'inline_ok': not compared, 'default': {'ret': ret},
                    **({'arg_masks': masks} if masks else {})})

    # COMPARED full-path callee (exe call site 0x42bf98 verified in the
    # listing: SendSpecificMessage 6 pushes pop 0x18, receiver
    # chitin+0x952, pMessage = the image STATICBUFFER on both sides --
    # different image addresses, so that lane is masked to 0).
    stub('CNetwork::SendSpecificMessage', 'ssm_' + side, 'thiscall',
         6, 0x18, compared=True, ret=1,
         masks=[None, None, None, None, None, 0, None])
    # ABSORBED: both sides CALL ~CString at the exit / scope end.
    stub('CString::~CString', 'csdtor_' + side, 'thiscall', 0, 0)
    # exe's `sHostName == ""` is CRT strcmp; ours' is compat
    # CStringCompare.  The temp m_pchData is stub-built on both sides
    # (the op= stubs write nothing), so NEITHER side can run the real
    # comparison -- per-set rets carry the branch outcome symmetrically.
    scmp = inp.get('scmp', 0)
    if exe:
        stub('CRT::strcmp', 'strcmp_orig', 'cdecl', 2, 0, ret=scmp)
        # exe INLINES GetHostPlayerName; these op= calls are its two
        # arms -- absorbed, the temp content is never observed.
        stub('CString::operator=(LPCTSTR)', 'opassign_lpctstr_orig',
             'thiscall', 1, 4)
        stub('CString::operator=(const CString&)',
             'opassign_ref_orig', 'thiscall', 1, 4)
    else:
        # exe INLINES the guards as byte reads [chitin+0x1032/0x1033];
        # ours calls them -- per-set rets carry the same guard bytes
        # (c42b2b0 pattern).
        stub('CNetwork::GetSessionOpen', 'gsessopen_ours', 'thiscall',
             0, 0, ret=inp.get('so', 0))
        stub('CNetwork::GetSessionHosting', 'gsesshost_ours', 'thiscall',
             0, 0, ret=inp.get('sh', 0))
        # ours calls the out-param form; exe inlines it (the two op=
        # stubs above).  Void: ret lane ignored.
        stub('CNetwork::GetHostPlayerName', 'ghostname_ours', 'thiscall',
             1, 4)
        # ours constructs the sHostName local out-of-line; exe inlines
        # the default ctor.  Ret PTEMP so the SSM CString& lane lands in
        # the stack region on both sides (see PTEMP).
        stub('CString::CString()', 'csdctor_ours', 'thiscall', 0, 0,
             ret=PTEMP)
        stub('CStringCompare', 'strcmpc_ours', 'cdecl', 2, 0, ret=scmp)
    return m


SETS = {
    'closed': dict(so=0, sh=0, hidx=-1, scmp=0),
    'hosting': dict(so=1, sh=1, hidx=-1, scmp=0),
    'no_host': dict(so=1, sh=0, hidx=-1, scmp=0),
    'send': dict(so=1, sh=0, hidx=2, scmp=1),
    'send_empty_name': dict(so=1, sh=0, hidx=2, scmp=0),
}
