"""0x42B2B0 CBaldurMessage::SendFullSettingsToClients(const CString&
sPlayerName) (thiscall, returns BOOL in full EAX).

Evidence docs/evidence/42B2B0.md (built here); survey task-225 rows
1-12 -- all CBaldurMessage, this one is the shared Send* helper that
row 1's caller 0x42B1F0 already exercised as a stub (c42b1f0); this
case runs its real body.

Exe body 0x42b2b0..0x42b414 (this=esi, SEH frame push -1 / push
0x808628 / fs:0): reads g_pChitin ds:0x8cf6d8, then guards on two
INLINED byte reads -- `mov cl,[eax+0x1032] / test` (GetSessionOpen)
and `mov cl,[eax+0x1033] / test` (GetSessionHosting), both je 0x42b404
(early path: unlink fs:0, `xor eax,eax`, `ret 4` = FALSE).  Full path:
inlines GetObjectGame (`mov eax,ds:0x8cf6dc / mov eax,[eax+0x1c54]`)
and GetMultiplayerSettings (`lea ecx,[eax+0x1bb2]`), then `call
0x5175f0` -- CMultiplayerSettings::GetDataSize (thiscall, pop 0) whose
eax lands in dwSize at [esp+4]; `lea edx,[esp+4] / push / lea
ecx,[esp+0xc] / push / lea ecx,[eax+0x1bb2] / call 0x517850` --
Marshal(&pMessage,&dwSize) (thiscall, pop 8; arg0 &pMessage at
[esp+0xc], arg1 &dwSize).  Then `mov esi,[esp+0x1c]` (the incoming
const CString& -- arg slot after 5 prologue pushes = 0x14) and
`mov eax,[esi] / push 0x8c5cf8 ("") / push eax / call 0x7e7a54` --
CRT strcmp, cdecl (`add esp,8` BEFORE the test), i.e. the exe expands
`sPlayerName != ""` to strcmp(m_pchData, "").  `test eax,eax / jne
0x42b3ac`: nonzero (name non-empty) jumps to the named branch which
pushes dwSize, pMessage, subtype byte ds:[0x84cf7c], type byte
ds:[0x84cf7a], flags eax=ds:[0x85e664] (SEND_GUARANTEED), esi (the
CString& -- by-value CString = the pointer itself) and calls 0x7a84f0
-- CNetwork::SendSpecificMessage (thiscall, 6 stack args, callee pops
0x18; receiver lea ecx,[chitin+0x952]).  The empty branch instead
constructs a stack temp via CString(LPCTSTR) 0x7fcc88 ("" literal,
callee pops its arg), then pushes dwSize, pMessage, subtype, type,
flags eax=ds:[0x85e66c]|[0x85e664]|[0x85e660]
(SEND_JOINING_PLAYERS|SEND_GUARANTEED|SEND_ALL_PLAYERS = 0xB00) and
lea eax,[esp+0x20] (the temp) -- same SendSpecificMessage call.  Both
branches meet at 0x42b3e0: `mov eax,[esp+8] / push eax / call
0x7fc984` -- operator delete (cdecl, `add esp,4`), UNCONDITIONAL --
the exe never uses CreateBuffer/STATICBUFFER here (pMessage comes
from Marshal; no 0x4000 compare, no 0x8d8fe4 anywhere); the delete
runs real CRT free down to HeapFree (see divergence 5).  Then
`mov eax,1`, unlink fs:0, `ret 4` (TRUE).

Ours (src/CMessage.cpp:1306-1341, same shape): same two guards but as
calls (ILT -> ?GetSessionOpen@CNetwork@@QAEEXZ /
?GetSessionHosting@CNetwork@@QAEEXZ), GetObjectGame + GetMultiplayer
Settings as calls, GetDataSize/Marshal calls, `sPlayerName != ""` via
compat CStringCompare(const char*, const char*) call, broadcast branch
constructs CString("") via the compat CString(LPCTSTR) ctor and
destroys it after, `delete[] pMessage` UNCONDITIONAL (same as exe --
ours never calls CreateBuffer in this function either), `ret 4` with
eax = 0 / 1.

Divergences, all absorbed by the stub net: (1) the exe INLINES both
session getters as byte reads while ours CALLS them -- ours-only
absorbed stubs whose per-set rets carry the same guard bytes the exe
reads from the planted chitin block (c42b1f0 pattern); (2) the exe
INLINES GetObjectGame + GetMultiplayerSettings ([0x8cf6dc]+0x1c54,
lea ecx,[game+0x1bb2]) while ours CALLS both -- ours-only absorbed
stubs retting the same planted addresses; (3) the exe expands
`sPlayerName != ""` to CRT strcmp 0x7e7a54 (real leaf code, runs
against the planted chars, no stub) while ours calls compat
CStringCompare -- ours-only absorbed stub with per-set ret (1
non-empty / 0 empty) carrying the same branch outcome; (4) the
empty-string temp: CString(LPCTSTR) ctor + ~CString -- both sides
CALL them here (exe 0x7fcc88 / 0x7fcc1a, ours compat map symbols),
absorbed inline_ok stubs; exe passes the temp's LEA while ours'
RelWithDebInfo codegen passes the ctor's eax return -- the ctor stub
rets PTEMP (0x10030000, a parked slot INSIDE the emulated stack
region, c41dfe0 trick) so both recorded CString& lanes normalize to
STACK*; (5) the tail delete[] -- exe calls operator delete 0x7fc984,
ours its own delete[] -- both run REAL CRT code down to their heap
free import: exe's VC6 free reaches HeapFree (kernel32 IAT 0x8471e4,
absorbed stdcall stub ret 1 -- with the Marshal-written planted
buffer the heap validation no longer takes the early-out arm at
0x7e96fc it took on stack residue), ours' ucrt chain reaches free
(IAT slot via ('import','free'), absorbed cdecl stub, no-op on any
pointer), so both sides "free" the same planted buffer harmlessly.

Constants cross-checked against exe .data and our statics: MSG_TYPE_
MPSETTINGS ds:[0x84cf7a] = 0x4D == ours 77, MSG_SUBTYPE_MPSETTINGS_
FULLSET ds:[0x84cf7c] = 0x53 == ours 83, SEND_GUARANTEED ds:[0x85e664]
= 0x200 == ours 0x200, SEND_ALL_PLAYERS ds:[0x85e660] = 0x100 == ours
0x100, SEND_JOINING_PLAYERS ds:[0x85e66c] = 0x800 == ours 0x800 --
they ride into the compared SendSpecificMessage record as pushed
values, no stubs.

Stub net: COMPARED, same rec name both sides --
CMultiplayerSettings::GetDataSize (exe 0x5175f0 / ours map QAEIXZ,
thiscall pop 0, ret 12), CMultiplayerSettings::Marshal (exe 0x517850 /
ours map QAEXPAPAEPAI@Z, thiscall 2 args pop 8, void) whose stub
mirrors the real Marshal's out-contract with rets_writes
([&pMessage] = planted buf, [&dwSize] = 12 -- without the write the
exe sends stack residue as pMessage while ours sends its 0-init
local and the call lane can never match) and
CNetwork::SendSpecificMessage (exe 0x7a84f0 / ours map
QAEEABVCString@@IEEPAXI@Z -- BOOLEAN return, BYTE/BYTE/LPVOID/DWORD
tail, thiscall 6 args pop 0x18, ret 1) -- so the
full-path call stream (names, receiver g_pChitin+0x952 / game+0x1bb2,
buffers, constants, CString& ptr or STACK* temp) and the rets
are the measured surface.  ABSORBED (inline_ok): ours-only
GetSessionOpen / GetSessionHosting / GetObjectGame / GetMultiplayer
Settings / CStringCompare with per-set rets, both-side CString(LPCTSTR)
ctor (rets PTEMP) + ~CString, both-side heap-free leaves (exe IAT
HeapFree 0x8471e4 / ours ('import','free')).

Fixture: this = blk_alloc(0xF8) zero-filled (never dereferenced, it
only rides as the target's receiver); chitin = blk_alloc(0x1100)
planted into the g_pChitin slot on BOTH sides (exe literal 0x8CF6D8 /
ours map ?g_pChitin@@3PAVCChitin@@A) with [chitin+0x1032] = so and
[chitin+0x1033] = sh; game = blk_alloc(0x1100) planted into the
g_pBaldurChitin slot (exe literal 0x8CF6DC / ours map) with
[game+0x1C54] = game for the exe's inlined GetObjectGame; the CString
arg object = a 4-byte cell (the CString object itself: m_pchData),
pushed by ADDRESS ('ref' -- 'val' would push the cell's CONTENT and
hand the exe a char* where it expects a CString&), holding a pointer
to a planted VC6-shaped blob (12-byte CStringData header + chars -- the
compat CString is the same shape) -- SAME blob address both sides via
the BLK_PTR reset; nRefs/-len header bytes are never read (only
m_pchData chars reach strcmp / CStringCompare).  buf = blk_alloc
(Marshal's out buffer, written by the stub's rets_writes; both sides
delete[] it after the send).  this_init is re-snapshotted after the
fill (c40dba0 pattern).

Sets (4) -- the guard matrix plus the two send branches:
closed         so=0 sh=0 name="HOST" -> FALSE at guard 1
open_not_host  so=1 sh=0 name="HOST" -> FALSE at guard 2
named          so=1 sh=1 name="HOST" -> TRUE, flags 0x200, CString&
                                          = the planted arg cell
broadcast      so=1 sh=1 name=""     -> TRUE, flags 0xB00, CString&
                                          = STACK* temp ("" ctor)

Expected verdict EQUAL per set: compared lane is the target return
(0/0/1/1) and the full-path compared call stream; the strcmp, temps,
SEH frames and fs:0 unlink all live outside the compared lanes.
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033, net=0x952,
               object_game=0x1C54, msettings=0x1BB2)
HDR_LEN = 12  # VC6 CStringData: nRefs/nDataLength/nAllocLength
# parked "" temp-CString slot INSIDE the emulated stack region
# (c41dfe0 trick): the broadcast arm builds CString("") fresh, exe
# passes its LEA (STACK*), ours' RelWithDebInfo codegen passes the
# ctor stub's eax -- returning this slot keeps both call lanes 'STACK*'.
PTEMP = 0x10030000


def _cstr_plant(m, s):
    """Plant a VC6-shaped CString blob and return the cell address
    that holds m_pchData (the CString object itself)."""
    chars = s.encode() + b'\0'
    blob = m.blk_alloc(HDR_LEN + 16)
    cell = m.blk_alloc(4)
    m.uc.mem_write(blob, struct.pack('<iii', -1, len(chars), 15))
    m.uc.mem_write(blob + HDR_LEN, chars)
    m.uc.mem_write(cell, struct.pack('<I', blob + HDR_LEN))
    return cell


CASE = {
    'name': 'CBaldurMessage::SendFullSettingsToClients',
    'short': 'CBaldurMessage SendFullSettingsToClients',
    'exe': 0x42B2B0,
    'ours': ('map', '?SendFullSettingsToClients@CBaldurMessage'
                    '@@QAEHABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gsessopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsesshost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gobjgame_ours': ('map',
                          '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gms_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame'
                     '@@QAEPAVCMultiplayerSettings@@XZ'),
        'csctor_orig': 0x7FCC88,
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'strcmpc_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'gds_orig': 0x5175F0,
        'gds_ours': ('map', '?GetDataSize@CMultiplayerSettings@@QAEIXZ'),
        'marshal_orig': 0x517850,
        'marshal_ours': ('map',
                         '?Marshal@CMultiplayerSettings@@QAEXPAPAEPAI@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork'
                            '@@QAEEABVCString@@IEEPAXI@Z'),
        # ours' real CRT delete[] (pMessage==0) reaches ucrt free through
        # its IAT -- bind the slot so the thunk lands on a stub, not int3
        'free_ours': ('import', 'free'),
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
    game = blk_alloc(0x1100)
    this = blk_alloc(CASE['this_size'])
    chars = inp.get('name', '').encode() + b'\0'
    blob = blk_alloc(HDR_LEN + 16)
    buf = blk_alloc(HDR_LEN + 16)      # Marshal's out buffer (stub-written)
    ccell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('sPlayerName', ccell, 4, 'ref')])

    m.uc.mem_write(this, bytes(CASE['this_size']))
    # the planted CString blob: 12-byte header + chars, cell holds
    # m_pchData (only the chars are ever read -- strcmp / CStringCompare)
    m.uc.mem_write(blob, struct.pack('<iii', -1, len(chars), 15))
    m.uc.mem_write(blob + HDR_LEN, chars)
    m.uc.mem_write(ccell, struct.pack('<I', blob + HDR_LEN))
    m.uc.mem_write(PTEMP, struct.pack('<I', blob + HDR_LEN))
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(chitin + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(chitin + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    # exe's inlined GetObjectGame reads [g_pBaldurChitin + 0x1C54]
    m.uc.mem_write(game + EXE_OFF['object_game'], struct.pack('<I', game))
    # game+0x1BB2 is the CMultiplayerSettings receiver both sides ride on
    m.uc.mem_write(game + EXE_OFF['msettings'], bytes(4))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'inline_ok': not compared, 'default': {'ret': ret}})

    # COMPARED full-path callees (exe call sites verified in the listing:
    # GetDataSize pop 0; Marshal `push &dwSize / push &pMessage` pop 8;
    # SendSpecificMessage 6 pushes pop 0x18, receiver chitin+0x952).
    stub('CMultiplayerSettings::GetDataSize', 'gds_' + side, 'thiscall',
         0, 0, compared=True, ret=12)
    # Marshal's real contract outs pMessage + dwSize through its pointer
    # args -- the stub mirrors that with rets_writes (slot 0 = &pMessage
    # gets the planted buffer, slot 1 = &dwSize gets GetDataSize's 12);
    # otherwise the exe side sends stack residue as pMessage while ours
    # sends its 0-init local and the SSM call lane can never match.
    m.add_stub({'name': 'CMultiplayerSettings::Marshal',
                'kind': 'code', 'addr': addrs['marshal_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'inline_ok': False,
                'rets_writes': [[(0, [buf]), (1, [HDR_LEN])]]})
    stub('CNetwork::SendSpecificMessage', 'ssm_' + side, 'thiscall',
         6, 0x18, compared=True, ret=1)
    # ABSORBED: the "" temp (both sides CALL ctor+dtor here; the temp
    # lives in stack scratch, not a compared lane).  The ctor rets PTEMP
    # so ours' eax-passed &temp lands in the stack region (see PTEMP).
    stub('CString::CString(LPCTSTR)', 'csctor_' + side, 'thiscall', 1, 4,
         ret=PTEMP)
    stub('CString::~CString', 'csdtor_' + side, 'thiscall', 0, 0)
    if not exe:
        # exe INLINES the guards as byte reads [chitin+0x1032/0x1033];
        # ours calls them -- per-set rets carry the same guard bytes.
        stub('CNetwork::GetSessionOpen', 'gsessopen_ours', 'thiscall',
             0, 0, ret=inp.get('so', 0))
        stub('CNetwork::GetSessionHosting', 'gsesshost_ours', 'thiscall',
             0, 0, ret=inp.get('sh', 0))
        # exe INLINES GetObjectGame + GetMultiplayerSettings; ours calls
        # both -- rets carry the same planted addresses.
        stub('CBaldurChitin::GetObjectGame', 'gobjgame_ours', 'thiscall',
             0, 0, ret=game)
        stub('CInfGame::GetMultiplayerSettings', 'gms_ours', 'thiscall',
             0, 0, ret=game + EXE_OFF['msettings'])
        # exe expands `sPlayerName != ""` to CRT strcmp (real leaf, runs
        # against the planted chars); ours calls compat CStringCompare --
        # per-set ret carries the same branch outcome.
        stub('CStringCompare', 'strcmpc_ours', 'cdecl', 2, 0,
             ret=1 if inp.get('name', '') else 0)
        # ours' delete[] pMessage (0 from the no-write Marshal stub) runs
        # the real CRT chain ??_V -> ??3 -> _free -> IAT; free(0) is a
        # no-op on both sides (exe's static CRT no-ops it too).  cdecl:
        # call site cleans its own arg, so pop 0.
        m.add_stub({'name': 'CRT::free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # exe's delete[] pMessage runs its real CRT free; with the
        # Marshal-written planted buffer the heap validation now reaches
        # HeapFree (kernel32 IAT 0x8471e4, unbound -> wild eip; the old
        # stack-residue arg took the early-out arm at 0x7e96fc instead).
        # stdcall HeapFree(hHeap, flags, ptr) -> 1 = success, frees the
        # plant exactly as ours' free stub no-ops it.
        m.add_stub({'name': 'HeapFree', 'kind': 'iat', 'addr': 0x8471E4, 'side': 'orig',
                    'conv': 'stdcall', 'nargs': 3, 'pop': 12,
                    'inline_ok': True, 'default': {'ret': 1}})
    return m


SETS = {
    'closed': dict(so=0, sh=0, name='HOST'),
    'open_not_host': dict(so=1, sh=0, name='HOST'),
    'named': dict(so=1, sh=1, name='HOST'),
    'broadcast': dict(so=1, sh=1, name=''),
}
