"""CBaldurMessage::SendCharacterControlToServer -- differential emu.

exe 0x42b8b0 (CBaldurMessage::SendCharacterControlToServer,
src/CMessage.cpp:1553) vs ours
?SendCharacterControlToServer@CBaldurMessage@@QAEHAAVCString@@HEE@Z.

Decoded exe path (listing /tmp/task225/42b850.lst + fresh disasm
0x42b8b0..0x42ba3e): guards test [chitin+0x1032] (GetSessionOpen) and
[chitin+0x1033]==1 (GetSessionHosting) -> FALSE; inlined
GetHostPlayerName: [chitin+0x10e0] == -1 -> temp CString = "" via
operator=(LPCTSTR) 0x7fcd57, else operator=(const CString&) 0x7fcd07
from the player table; strcmp #1 temp vs "" -> 0 = FALSE; `mov
esi,[esp+0x1c] / mov eax,[esi]` loads sPlayerName's m_pchData, strcmp
#2 vs "" -> je playerID = 0, else FindPlayerIDByName(sPlayerName,
FALSE) 0x7a72b0; CreateBuffer: `cmp ds:[0x8abe0c],0xa / jb` -- the
image value is 0x4000 so the STATICBUFFER arm (esi = 0x8d8fe4) always
runs and the buffer is never freed; payload [esi]=slot,
[esi+4]=playerID, [esi+8]=bFlush, [esi+9]=bCharUpdate;
SendSpecificMessage 0x7a84f0 (sHostName&, 0x200, type 0x4d, subtype
0x63 [image 0x84cf80 == MSG_SUBTYPE_MPSETTINGS_CHAR_CONTROL, ours
src/CMessage.cpp:577], pMessage, dwSize 0xa); ~CString; TRUE / FALSE.

ours (src/CMessage.cpp:1554) matches shape: same guards, out-param
GetHostPlayerName, CStringCompare gates, conditional
FindPlayerIDByName, dwSize = 4+4+1+1 = 10, same payload order, same
constants.

Fixture: this = blk_alloc(0xF8) zero-filled (only rides as receiver);
chitin = blk_alloc(0x1100) planted into the g_pChitin slot on BOTH
sides (exe literal 0x8CF6D8 / ours map ?g_pChitin@@3PAVCChitin@@A)
with [chitin+0x1032] = so, [chitin+0x1033] = sh, [chitin+0x10e0] =
hidx; the sPlayerName CString& = a 4-byte cell holding m_pchData ->
planted VC6-shaped blob (12-byte header + chars), pushed by ADDRESS
('ref') -- SAME addresses both sides via the BLK_PTR reset.
nCharacterSlot = 0x2A, bFlush = 1, bCharUpdate = 0 on every set
(payload writes land in the unobserved static buffer).

The TWO same-address comparison gates (host temp and sPlayerName) are
driven by a scripted 'rets' list on the strcmp/CStringCompare stubs:
send [1,1] passes both, send_empty_player [1,0] fails the second --
the playerID=0 arm (no FindPlayerIDByName call) -- no_host [0] fails
the first.  FindPlayerIDByName is COMPARED (fires only in send, ret
0x22 both sides), SendSpecificMessage is COMPARED with the pMessage
lane masked (exe static buffer vs ours static buffer, different image
addresses); the temp m_pchData, op= temps, SEH frame and fs:0 unlink
live outside the compared lanes.

Sets (5) -- guard matrix, host-name gate, and the playerID flip pair:
closed            so=0 sh=0 hidx=-1 scmps=[]    -> FALSE at guard 1
hosting           so=1 sh=1 hidx=-1 scmps=[]    -> FALSE at guard 2
no_host           so=1 sh=0 hidx=-1 scmps=[0]   -> FALSE at the
                                                    host-"" gate
send              so=1 sh=0 hidx=2  scmps=[1,1] -> full path,
                                                    FindPlayerIDByName
                                                    (0x22), SSM sent,
                                                    returns TRUE
send_empty_player so=1 sh=0 hidx=2  scmps=[1,0] -> playerID = 0 arm,
                                                    NO FindPlayerIDBy
                                                    Name, SSM still
                                                    sent, TRUE

Expected verdict EQUAL per set: compared lanes are the target return
and the compared call stream (send vs send_empty_player flip = the
FindPlayerIDByName record present only in send; SSM lanes identical,
dwSize 0xa, subtype 0x63).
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
PLAYER_ID = 0x22  # FindPlayerIDByName stub ret, same both sides

CASE = {
    'name': 'CBaldurMessage::SendCharacterControlToServer',
    'short': 'CBaldurMessage SendCharacterControlToServer',
    'exe': 0x42B8B0,
    'ours': ('map', '?SendCharacterControlToServer@CBaldurMessage'
                    '@@QAEHAAVCString@@HEE@Z'),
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
        'fpn_orig': 0x7A72B0,
        'fpn_ours': ('map', '?FindPlayerIDByName@CNetwork'
                            '@@QAEIABVCString@@E@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork'
                            '@@QAEEABVCString@@IEEPAXI@Z'),
    },
    # exe mangle ret H (int): TRUE `mov eax,1` / FALSE `xor eax,eax`
    # are full-EAX writes, so u32 is safe (no dead high bits, unlike
    # row 6's BOOLEAN `xor al,al`).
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
    chars = inp.get('name', 'PLAYER').encode() + b'\0'
    blob = blk_alloc(HDR_LEN + 16)
    ccell = blk_alloc(4)
    ncell = blk_alloc(4)
    bcell = blk_alloc(4)
    ucell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('sPlayerName', ccell, 4, 'ref'),
                 ('nCharacterSlot', ncell, 4, 'val'),
                 ('bFlush', bcell, 4, 'val'),
                 ('bCharUpdate', ucell, 4, 'val')])

    m.uc.mem_write(this, bytes(CASE['this_size']))
    # the planted CString blob: 12-byte header + chars, cell holds
    # m_pchData (only the chars would ever be read -- strcmp is stubbed)
    m.uc.mem_write(blob, struct.pack('<iii', -1, len(chars), 15))
    m.uc.mem_write(blob + HDR_LEN, chars)
    m.uc.mem_write(ccell, struct.pack('<I', blob + HDR_LEN))
    m.uc.mem_write(ncell, struct.pack('<I', 0x2A))
    m.uc.mem_write(bcell, struct.pack('<I', 1))
    m.uc.mem_write(ucell, struct.pack('<I', 0))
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

    # COMPARED full-path callees (exe call sites verified in the
    # listing: FindPlayerIDByName `push 0 / push esi / lea
    # ecx,[eax+0x952]` pop 8; SendSpecificMessage 6 pushes pop 0x18,
    # receiver chitin+0x952, pMessage = the image STATICBUFFER on both
    # sides -- different image addresses, so that lane is masked to 0).
    stub('CNetwork::FindPlayerIDByName', 'fpn_' + side, 'thiscall',
         2, 8, compared=True, ret=PLAYER_ID, masks=[None, None, 0xFF])
    stub('CNetwork::SendSpecificMessage', 'ssm_' + side, 'thiscall',
         6, 0x18, compared=True, ret=1,
         masks=[None, None, None, None, None, 0, None])
    # ABSORBED: both sides CALL ~CString at the exit / scope end.
    stub('CString::~CString', 'csdtor_' + side, 'thiscall', 0, 0)
    # exe's two `== ""` gates are CRT strcmp; ours' are compat
    # CStringCompare.  The temps' m_pchData is stub-built on both sides
    # (the op= stubs write nothing), so NEITHER side can run the real
    # comparison -- the scripted rets carry BOTH gate outcomes in
    # order (host gate first, then sPlayerName gate), symmetrically
    # per side (c4052d0/c42d860 rets-script pattern).
    scmps = list(inp.get('scmps', []))
    if exe:
        m.add_stub({'name': 'CRT::strcmp', 'kind': 'code',
                    'addr': addrs['strcmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'rets': scmps})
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
        m.add_stub({'name': 'CStringCompare', 'kind': 'code',
                    'addr': addrs['strcmpc_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'rets': scmps})
    return m


SETS = {
    'closed':            dict(so=0, sh=0, hidx=-1, scmps=[]),
    'hosting':           dict(so=1, sh=1, hidx=-1, scmps=[]),
    'no_host':           dict(so=1, sh=0, hidx=-1, scmps=[0]),
    'send':              dict(so=1, sh=0, hidx=2, scmps=[1, 1]),
    'send_empty_player': dict(so=1, sh=0, hidx=2, scmps=[1, 0]),
}
