"""0x42B420 CBaldurMessage::OnSettingsFullSet(int nMsgFrom, BYTE*
pMessage, DWORD dwSize) (thiscall, returns BOOL in full EAX).

Evidence docs/evidence/42B420.md (built here); survey task-225 row 2.
Exe body 0x42b420..0x42b488 (flat, no prologue/SEH, ECX never read --
this rides in unused): reads g_pChitin ds:0x8cf6d8, then guards on two
INLINED byte reads -- `mov cl,[eax+0x1032] / test` (GetSessionOpen)
and `cmp byte [eax+0x1033],1` (GetSessionHosting == TRUE), both je
0x42b48b.  Then it INLINES GetHostPlayerID against net = chitin+0x952:
`mov eax,[ecx+0x78e]` (host index; `cmp eax,-1 / xor eax,eax` maps -1
to ID 0 -- no host -- without reading the table) else `mov eax,[ecx+
eax*4+0x74e]` -- the host player ID from the per-slot ID table; `push 0 / push eax / call 0x7a7320` --
CNetwork::FindPlayerLocationByID(UINT, BOOL) (thiscall, 2 stack args,
callee pops 8; receiver lea ecx,[chitin+0x952]); `cmp [esp+4],eax /
jne 0x42b48b` -- nMsgFrom vs returned location.  Full path: `mov
eax,[esp+0xc] / mov ecx,[esp+8]` (dwSize, pMessage), `mov edx,
ds:0x8cf6dc / push eax / push ecx / mov ecx,[edx+0x1c54] / add
ecx,0x1bb2 / call 0x517b50` -- CMultiplayerSettings::Unmarshal(BYTE*,
DWORD) (thiscall, 2 stack args, callee pops 8; receiver =
[g_pBaldurChitin->game +0x1c54]+0x1bb2), `mov eax,1`, `ret 0xc` --
ret pops the 3 stack args only (this in ECX, MSVC __thiscall), i.e.
the same convention as ours.

Ours (src/CMessage.cpp:1343-1358, map
?OnSettingsFullSet@CBaldurMessage@@QAEHHPAEI@Z, address comment
// 0x42B420 verified): same shape -- the same two guards as CALLS
(?GetSessionOpen@CNetwork@@QAEEXZ / ?GetSessionHosting@CNetwork@
@@QAEEXZ), GetHostPlayerID (?GetHostPlayerID@CNetwork@@QAEIXZ) as a
call instead of the exe's inlined table walk, FindPlayerLocationByID
(?FindPlayerLocationByID@CNetwork@@QAEHIE@Z, // 0x7A7320 verified in
src/CNetwork.cpp:2092), then g_pBaldurChitin->GetObjectGame()
(?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ)
->GetMultiplayerSettings() (?GetMultiplayerSettings@CInfGame@@QAEPAV
CMultiplayerSettings@@XZ) ->Unmarshal (?Unmarshal@CMultiplayer
Settings@@QAEXPAEI@Z, // 0x517B50 verified in
src/CMultiplayerSettings.cpp:273) and TRUE -- no CRT/CString leaves on
either side, so no heap stubs at all.

Divergences, all absorbed by the stub net: (1) the exe INLINES both
session getters as byte reads while ours CALLS them -- ours-only
absorbed stubs whose per-set rets carry the same guard bytes the exe
reads from the planted chitin block (c42b1f0 pattern); (2) the exe
INLINES GetHostPlayerID as [net+0x78e] / [net+idx*4+0x74e] while ours
CALLS it -- ours-only absorbed stub retting the same ID the exe's
inlined walk produces (the planted table entry when hidx != -1, or 0
when hidx = -1 -- the exe's xor-eax no-host arm, exercised by set
host_idx_neg1); (3) the exe
INLINES GetObjectGame + GetMultiplayerSettings ([0x8cf6dc]+0x1c54,
+0x1bb2) while ours CALLS both -- ours-only absorbed stubs retting the
same planted addresses (c42b2b0 pattern).

Stub net: COMPARED, same rec name both sides --
CNetwork::FindPlayerLocationByID (exe 0x7a7320 / ours map QAEHIE@Z,
thiscall 2 stack args pop 8; per-set ret carries the location the real
callee would look up; BOOL arg lane masked at BYTE width -- ours
declares E so VC6 may push garbage high bits, exe pushes a clean
`push 0`), CMultiplayerSettings::Unmarshal (exe 0x517b50 / ours map
QAEXPAEI@Z, thiscall 2 stack args pop 8, void) -- so the full-path
call stream (names, receiver chitin+0x952 / game+0x1bb2, pMessage
pointer, dwSize) and the rets are the measured surface.

Fixture: this = blk_alloc(0xF8) zero-filled (neither body reads or
writes it); chitin = blk_alloc(0x1100) planted into the g_pChitin slot
on BOTH sides (exe literal 0x8CF6D8 / ours map
?g_pChitin@@3PAVCChitin@@A) with [chitin+0x1032] = so, [chitin+
0x1033] = sh, [chitin+0x952+0x78e] = hidx and the host ID planted at
[chitin+0x952+0x74e+hidx*4] (slot 0 when hidx = -1); game =
blk_alloc(0x1100) planted into the g_pBaldurChitin slot (exe literal
0x8CF6DC / ours map) with [game+0x1C54] = game for the exe's inlined
GetObjectGame; buf = blk_alloc (the pMessage buffer, pointer only --
Unmarshal is stubbed so its bytes are never read); nMsgFrom / pMessage
/ dwSize planted in 4-byte cells pushed as 'val' args.  BLK_PTR reset
at the top keeps every plant at identical addresses across the two
build() calls; this_init is re-snapshotted after the fill (c40dba0
pattern).

Sets (5) -- the guard matrix, the nMsgFrom compare and the host-ID
table walk:
closed         so=0 sh=0 -> FALSE at guard 1
hosting        so=1 sh=1 -> FALSE at guard 2
wrong_from     so=1 sh=0 nMsgFrom=HID+1, fpib ret=HID -> FALSE at the
               location compare
full           so=1 sh=0 nMsgFrom=HID, fpib ret=HID -> TRUE +
               Unmarshal(buf, 12)
host_idx_neg1  so=1 sh=0 hidx=-1 (exe's no-host arm -> ID 0),
               nMsgFrom=HID -> TRUE + Unmarshal (same ours-side stub
               rets, GetHostPlayerID ret 0)

Expected verdict EQUAL per set: compared lane is the target return
(0/0/0/1/1), the FindPlayerLocationByID call+ret and the Unmarshal
call; the guards, the host-ID table walk and the receiver arithmetic
live outside the compared lanes or ride identical planted bytes.
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033, net=0x952,
               object_game=0x1C54, msettings=0x1BB2)
HID = 0x11  # planted host player ID (the ID table entry, not an offset)


CASE = {
    'name': 'CBaldurMessage::OnSettingsFullSet',
    'short': 'CBaldurMessage OnSettingsFullSet',
    'exe': 0x42B420,
    'ours': ('map', '?OnSettingsFullSet@CBaldurMessage@@QAEHHPAEI@Z'),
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
        'ghostid_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
        'gobjgame_ours': ('map',
                          '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gms_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame'
                     '@@QAEPAVCMultiplayerSettings@@XZ'),
        'fpib_orig': 0x7A7320,
        'fpib_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        'unmarshal_orig': 0x517B50,
        'unmarshal_ours': ('map', '?Unmarshal@CMultiplayerSettings'
                                  '@@QAEXPAEI@Z'),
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
    buf = blk_alloc(32)
    ncell = blk_alloc(4)
    pcell = blk_alloc(4)
    dcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('nMsgFrom', ncell, 4, 'val'),
                                    ('pMessage', pcell, 4, 'val'),
                                    ('dwSize', dcell, 4, 'val')])

    m.uc.mem_write(this, bytes(CASE['this_size']))
    m.uc.mem_write(ncell, struct.pack('<I', inp.get('nfrom', HID)))
    m.uc.mem_write(pcell, struct.pack('<I', buf))
    m.uc.mem_write(dcell, struct.pack('<I', 12))
    # g_pChitin / g_pBaldurChitin slots on BOTH sides (exe literal /
    # ours map); the exe's inlined guards read the planted bytes.
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(chitin + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(chitin + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    # exe's inlined GetHostPlayerID: host index at [net+0x78e], the ID
    # table at [net+idx*4+0x74e] (net = chitin+0x952; -1 -> eax = 0,
    # the no-host arm -- the table is only read when hidx != -1)
    hidx = inp.get('hidx', 2)
    m.uc.mem_write(chitin + EXE_OFF['net'] + 0x78e,
                   struct.pack('<i', hidx))
    hid = 0 if hidx == -1 else HID
    m.uc.mem_write(chitin + EXE_OFF['net'] + 0x74e + hidx * 4,
                   struct.pack('<I', HID))
    # ours' GetHostPlayerID stub below rets this same hid, so the
    # FindPlayerLocationByID id lane matches on both sides.
    # exe's inlined GetObjectGame reads [g_pBaldurChitin + 0x1C54];
    # game+0x1BB2 is the CMultiplayerSettings receiver both sides ride.
    m.uc.mem_write(game + EXE_OFF['object_game'], struct.pack('<I', game))
    m.uc.mem_write(game + EXE_OFF['msettings'], bytes(4))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'inline_ok': not compared, 'default': {'ret': ret}})

    # COMPARED full-path callees (exe call sites verified in the
    # listing: FindPlayerLocationByID `push 0 / push eax` pop 8,
    # receiver chitin+0x952; Unmarshal `push dwSize / push pMessage`
    # pop 8, receiver [game+0x1c54]+0x1bb2).
    # arg_masks aligned to raw args (idx0 = receiver): the BOOL arg lane
    # is BYTE-typed in ours (E) -- mask at declared width so any dead
    # high-word garbage from ours' codegen drops out (task-216 rule);
    # exe pushes a clean `push 0`, which masks to itself.
    m.add_stub({'name': 'CNetwork::FindPlayerLocationByID',
                'kind': 'code', 'addr': addrs['fpib_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'inline_ok': False, 'arg_masks': [None, None, 0xFF],
                'default': {'ret': inp.get('fpib', HID)}})
    stub('CMultiplayerSettings::Unmarshal', 'unmarshal_' + side,
         'thiscall', 2, 8, compared=True, ret=0)
    if not exe:
        # exe INLINES the guards as byte reads [chitin+0x1032/0x1033]
        # and GetHostPlayerID as the ID-table walk; ours calls them --
        # per-set rets carry the same guard bytes / host ID.
        stub('CNetwork::GetSessionOpen', 'gsessopen_ours', 'thiscall',
             0, 0, ret=inp.get('so', 0))
        stub('CNetwork::GetSessionHosting', 'gsesshost_ours', 'thiscall',
             0, 0, ret=inp.get('sh', 0))
        stub('CNetwork::GetHostPlayerID', 'ghostid_ours', 'thiscall',
             0, 0, ret=hid)
        # exe INLINES GetObjectGame + GetMultiplayerSettings; ours
        # calls both -- rets carry the same planted addresses.
        stub('CBaldurChitin::GetObjectGame', 'gobjgame_ours', 'thiscall',
             0, 0, ret=game)
        stub('CInfGame::GetMultiplayerSettings', 'gms_ours', 'thiscall',
             0, 0, ret=game + EXE_OFF['msettings'])
    return m


SETS = {
    'closed': dict(so=0, sh=0, hidx=2, nfrom=HID, fpib=HID),
    'hosting': dict(so=1, sh=1, hidx=2, nfrom=HID, fpib=HID),
    'wrong_from': dict(so=1, sh=0, hidx=2, nfrom=HID + 1, fpib=HID),
    'full': dict(so=1, sh=0, hidx=2, nfrom=HID, fpib=HID),
    'host_idx_neg1': dict(so=1, sh=0, hidx=-1, nfrom=HID, fpib=HID),
}
