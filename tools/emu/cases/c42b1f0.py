"""0x42B1F0 CBaldurMessage::OnSettingsFullDemanded(int nMsgFrom) (thiscall,
returns BOOL in full EAX).

Evidence docs/evidence/42B1F0.md (built here); survey task-224 rows
10-12 (CBaldurMessage trio, grouped).  Exe body 0x42b1f0..0x42b2b0
(this=esi, SEH frame push -1 / push 0x808608 / fs:0): inlines the
stack CString() temp as `mov eax,ds:0x8c1758 / mov [esp+0x4],eax`
(the empty-rep pointer straight into the stack slot, no ctor call),
reads g_pChitin from ds:0x8cf6d8, then guards on two INLINED byte
reads -- `mov cl,[eax+0x1032] / test` (GetSessionOpen) and
`mov cl,[eax+0x1033] / test` (GetSessionHosting), both je 0x42b27c.
Either guard failing lands on the early path @0x42b27c: ~CString
0x7fcc1a on the stack temp, `xor eax,eax`, unlink fs:0, `ret 4`
(FALSE).  The full path: `mov edx,[esp+0x18]` (nMsgFrom; 5 prologue
pushes = 0x14 so arg0 sits at +0x18), `push &temp / push edx /
lea ecx,[eax+0x952] / call 0x7a7240` -- CNetwork::GetPlayerName
(thiscall, 2 stack args, callee pops 8; receiver =
g_pChitin+0x952), then `lea eax,[esp+0x4] / push eax / mov ecx,esi /
call 0x42b2b0` -- the private helper SendFullSettingsToClients
(thiscall, 1 stack arg, callee pops 4; its own body is out of scope
-- stubbed), then ~CString, `mov eax,1`, unlink, `ret 4` (TRUE).

Ours (src/CMessage.cpp:1291-1304, map
?OnSettingsFullDemanded@CBaldurMessage@@QAEHH@Z 0x68ebb0, verified
in the fresh build): same shape -- SEH frame with stack CString temp
at [ebp-0x10] (constructed via ILT 0x416419 ->
??0CString@@QAE@XZ), `mov ecx,ds:0xed93e8` for g_pChitin, receiver
`lea ecx,[ecx+0x952]`, the SAME two guards but as CALLS through ILT
0x40f092 / 0x418e49 -> map ?GetSessionOpen@CNetwork@@QAEEXZ /
?GetSessionHosting@CNetwork@@QAEEXZ (both return uchar E; ours
`test al,al`), then GetPlayerName via ILT 0x419637 -> map
?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z (void, push &temp then
push nMsgFrom), SendFullSettingsToClients via ILT 0x41b60d -> map
?SendFullSettingsToClients@CBaldurMessage@@QAEHABVCString@@@Z, then
~CString (ILT 0x42067b -> ??1CString@@QAE@XZ) and `ret 4` with eax =
esi (0 / 1).  All six ILT landings verified against the fresh map
(0x6b0c50 / 0x6b0c00 / 0x6b0ad0 / 0x69e8e0 / 0x90a0f0 / 0x90a120).

Divergences, all absorbed by the stub net (none reach the compared
lanes): (1) the exe INLINES both session getters as byte reads while
ours CALLS them -- ours-only absorbed stubs whose per-set rets carry
the same guard bytes the exe reads from the planted game block; (2)
the exe inlines the CString() temp while ours calls the compat
default ctor -- ours-only absorbed stub (the temp lives in stack
scratch, which is not a compared lane on either side, row-6
precedent).

Stub net: COMPARED, same rec name both sides --
CNetwork::GetPlayerName (exe 0x7a7240 / ours map QAEXHAAVCString@@,
thiscall 2 args pop 8) and CBaldurMessage::SendFullSettingsToClients
(exe 0x42b2b0 / ours map QAEHABVCString@@, thiscall 1 arg pop 4) --
so the full-path call stream (names, normalized args: receiver
g_pChitin+0x952, STACK* temp, nMsgFrom 3/4) and the callee rets are
the measured surface.  ABSORBED (inline_ok): both-side ~CString (exe
0x7fcc1a / ours map ??1CString@@QAE@XZ), ours-only CString default
ctor, ours-only GetSessionOpen / GetSessionHosting with per-set rets
(so / sh).  'returns' 'u32': exe `xor eax,eax` / `mov eax,1`, ours
`mov eax,esi` -- full EAX clean both sides.

Fixture: this = blk_alloc(0xF8) zero-filled (neither body reads or
writes it; it only rides as the SendFullSettingsToClients receiver);
game = blk_alloc(0x1100) planted into the g_pChitin slot on BOTH
sides (exe literal 0x8CF6D8; ours via map ?g_pChitin@@3PAVCChitin@@A
-- no ours-side literals), with [game+0x1032] = so and
[game+0x1033] = sh per set (the exe reads these bytes directly);
nMsgFrom planted in a 4-byte cell pushed as a 'val' arg.  BLK_PTR
reset at the top keeps every plant at identical addresses across the
two build() calls; this_init is re-snapshotted after the fill
(c40dba0 pattern).

Sets (4) -- the guard matrix plus an arg-plumbing probe:
closed         so=0 sh=0 nMsgFrom=3 -> FALSE at guard 1
open_not_host  so=1 sh=0 nMsgFrom=3 -> FALSE at guard 2
hosting_n3     so=1 sh=1 nMsgFrom=3 -> TRUE  (full path)
hosting_n4     so=1 sh=1 nMsgFrom=4 -> TRUE  (nMsgFrom rides into the
                                        GetPlayerName call record)

Expected verdict EQUAL per set: compared lane is the target return
(0/0/1/1), the full-path compared call stream, and the untouched
this/game lanes (the stack temps, SEH frames and fs:0 unlink all
live outside the compared lanes on both sides).
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033, net=0x952)

CASE = {
    'name': 'CBaldurMessage::OnSettingsFullDemanded',
    'short': 'CBaldurMessage OnSettingsFullDemanded',
    'exe': 0x42B1F0,
    'ours': ('map', '?OnSettingsFullDemanded@CBaldurMessage@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpbc_orig': 0x8CF6D8,
        'gpbc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'csctor_ours': ('map', '??0CString@@QAE@XZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'gsessopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsesshost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gpname_orig': 0x7A7240,
        'gpname_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'sfs_orig': 0x42B2B0,
        'sfs_ours': ('map',
                     '?SendFullSettingsToClients@CBaldurMessage'
                     '@@QAEHABVCString@@@Z'),
    },
    'returns': 'u32',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    exe = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    game = blk_alloc(0x1100)
    ncell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('nMsgFrom', ncell, 4, 'val')])

    # neither body touches `this` (receiver of the stubbed helper call
    # only) -- keep the lane zeroed; the fill goes in AFTER __init__
    # (which zeroes it again) so the snapshot below stays the truth.
    m.uc.mem_write(this, bytes(CASE['this_size']))
    m.uc.mem_write(ncell, struct.pack('<I', inp.get('nMsgFrom', 3)))
    # g_pChitin := game on BOTH sides (exe literal slot / ours map slot);
    # the exe's inlined guards read the planted guard bytes directly.
    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(game + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(game + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    # final_state replays the write log onto the this_init snapshot taken
    # inside Machine.__init__ -- plants must be folded into the snapshot
    # or the replay drops them (c40dba0 pattern).
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'inline_ok': not compared, 'default': {'ret': ret}})

    # COMPARED full-path callees: same rec name both sides (exe call
    # sites verified: GetPlayerName `push &temp / push edx`, callee
    # pops 8; SendFullSettingsToClients `push &temp`, callee pops 4).
    stub('CNetwork::GetPlayerName', 'gpname_' + side, 'thiscall', 2, 8,
         compared=True)
    stub('CBaldurMessage::SendFullSettingsToClients', 'sfs_' + side,
         'thiscall', 1, 4, compared=True, ret=1)
    # ABSORBED: the stack CString temp (exe inlines the ctor; ours
    # calls the compat one) -- stack scratch is not a compared lane.
    stub('CString::CString', 'csctor_ours', 'thiscall', 0, 0)
    stub('CString::~CString', 'csdtor_' + side, 'thiscall', 0, 0)
    if not exe:
        # exe INLINES both getters (byte reads [game+0x1032/0x1033]);
        # ours calls them -- absorbed ours-only stubs, per-set rets
        # carry the same guard bytes.
        stub('CNetwork::GetSessionOpen', 'gsessopen_ours', 'thiscall',
             0, 0, ret=inp.get('so', 0))
        stub('CNetwork::GetSessionHosting', 'gsesshost_ours', 'thiscall',
             0, 0, ret=inp.get('sh', 0))
    return m


SETS = {
    'closed': dict(so=0, sh=0, nMsgFrom=3),
    'open_not_host': dict(so=1, sh=0, nMsgFrom=3),
    'hosting_n3': dict(so=1, sh=1, nMsgFrom=3),
    'hosting_n4': dict(so=1, sh=1, nMsgFrom=4),
}
