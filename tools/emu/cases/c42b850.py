"""0x42B850 CBaldurMessage::OnSettingsPlayerReadySet(INT nMsgFrom,
BYTE* pMessage, DWORD dwSize) (thiscall, 3 stack args, callee pops
0xc, returns BOOLEAN in AL).

Evidence docs/evidence/42B850.md (built here); task-225 row 6 (27
lines).  Simplest On* row: guards -> size check -> 5-byte payload ->
single SetPlayerReady call.  Clone of the c42b420/c42b5e0 On* shape
minus the permission callees (no FPBL / GetPermission /
SetSinglePermission / SetPermission here).

Exe body 0x42b850..0x42b8a8 (frameless, 27 instrs): gpc=[0x8cf6d8];
guard1 `mov cl,[eax+0x1032] / test` je 0x42b8a6; guard2 `mov
cl,[eax+0x1033] / test` je 0x42b8a6 -- NOTE the test-zero form:
`!GetSessionHosting()` fails the gate (row 5's send used `cmp 1`;
this row's guard is the negation).  Size: eax=[0x85e670]
(SPEC_MSG_HEADER_LENGTH, image init 3 -- verified via pefile == ours
src/CNetwork.cpp:77), `lea ecx,[eax+5]` (3+4+1=8), cmp [esp+0xc]
(dwSize) jne FALSE.  Payload: ecx=[esp+8] (pMessage);
`mov dl,[eax+ecx+4]` (bValue at p+3+4 = p+7); `mov eax,[eax+ecx]`
(playerID at p+3) -- 8-byte message: 3-byte header + PLAYER_ID +
BOOLEAN.  Call: gpbc=[0x8cf6dc]; `mov ecx,[ecx+0x1c54]` (inlined
GetObjectGame) / `add ecx,0x1bb2` (inlined GetMultiplayerSettings ->
game+0x1bb2); push 1 (bFlush TRUE) / push edx (bValue) / push eax
(playerID) / call 0x518390 -- CMultiplayerSettings::SetPlayerReady
(thiscall 3 args pop 0xc; binding verified src/CMultiplayerSettings.cpp
:562 `// 0x518390`).  `mov al,1` TRUE / `xor al,al` FALSE, `ret 0xc`.

Ours (src/CMessage.cpp:1523, same shape): same two guards as calls,
dwSize != SPEC_MSG_HEADER_LENGTH+5 exit, payload reads
pMessage[3..7], SetPlayerReady(playerID, bValue, TRUE) on
GetObjectGame()->GetMultiplayerSettings(), return TRUE.  No src
change: ours already matches the exe on every path.

Divergences, all absorbed by the stub net: (1) exe INLINES the two
session guards as byte reads [chitin+0x1032/0x1033] while ours CALLS
them -- ours-only absorbed stubs, per-set rets carrying the same
guard bytes (c42b2b0 pattern); (2) exe INLINES GetObjectGame
([gpbc+0x1c54]) and GetMultiplayerSettings (+0x1bb2) while ours CALLS
both -- ours-only absorbed stubs retting game and game+0x1BB2 so the
SetPlayerReady receiver lane matches the exe's computed game+0x1bb2
(c42b5e0 pattern; ours-side struct offsets are never pinned as
numbers -- both ours member reads are stubbed at the call level).

Stub net: COMPARED, same rec name both sides --
CMultiplayerSettings::SetPlayerReady (exe 0x518390 / ours map
?SetPlayerReady@CMultiplayerSettings@@QAEXIEE@Z, thiscall 3 args pop
0xc, void, arg_masks [None,None,0xFF,0xFF] at the two BOOLEANs'
declared width -- exe pushes bValue zero-extended `xor edx/edx/mov
dl` and bFlush as literal 1) -- the call record (receiver
game+0x1bb2, playerID, bValue, bFlush) is the measured surface.

Fixture: this = blk_alloc(0xF8) zero-filled; chitin = blk_alloc(0x1100)
planted into the g_pChitin slot on BOTH sides (exe literal 0x8CF6D8 /
ours map ?g_pChitin@@3PAVCChitin@@A) with [+0x1032]=so, [+0x1033]=sh;
game = blk_alloc(0x1100) planted into g_pBaldurChitin (exe 0x8CF6DC /
ours map ?g_pBaldurChitin@@3PAVCBaldurChitin@@A) with [game+0x1C54] =
game and game+0x1BB2 zeroed; buf = blk_alloc(8) with the 8-byte
message struct.pack('<3BIB', 0,0,0, pid, bval); args: nMsgFrom val
cell, pMessage 'ref' cell -> buf, dwSize val cell; identical plant
addresses both sides via the BLK_PTR reset.

Sets (5) -- guard matrix + size gate + payload lane variation:
closed       so=0 sh=0 dwSize=8 -> FALSE at guard 1
not_hosting  so=1 sh=0 dwSize=8 -> FALSE at guard 2 (client receives)
bad_size     so=1 sh=1 dwSize=7 -> FALSE at the size gate
ok           so=1 sh=1 dwSize=8 pid=0x33 bval=1 -> SetPlayerReady
             (0x33, 1, 1) on both sides, TRUE
ok_zero      so=1 sh=1 dwSize=8 pid=0 bval=0 -> SetPlayerReady
             (0, 0, 1) on both sides, TRUE (payload lanes flow per
             set -- the flip proof vs ok)

Expected verdict EQUAL per set: compared lane is the target return
and the SetPlayerReady record (absent on the three FALSE sets,
present with per-set lanes on the two ok sets); the guard bytes, the
[0x85e670]=3 image constant, the SEH-less prologue and the `ret 0xc`
pop live outside the compared lanes.
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033,
               object_game=0x1C54, msettings=0x1BB2)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    exe = side == 'orig'

    # allocate ALL plants before the Machine so both sides get identical
    # addresses (BLK_PTR reset above); the writes land after __init__.
    chitin = blk_alloc(0x1100)
    game = blk_alloc(0x1100)
    this = blk_alloc(CASE['this_size'])
    buf = blk_alloc(8)
    ncell = blk_alloc(4)
    pcell = blk_alloc(4)
    dcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('nMsgFrom', ncell, 4, 'val'),
                 ('pMessage', pcell, 4, 'val'),  # 'val': cell CONTENT is
                 # the buf pointer; 'ref' would push &cell and the exe's
                 # [eax+ecx] payload reads would land in the cells.
                 ('dwSize', dcell, 4, 'val')])

    pid = inp.get('pid', 0x33)
    bval = inp.get('bval', 1)

    m.uc.mem_write(this, bytes(CASE['this_size']))
    m.uc.mem_write(buf, struct.pack('<3BIB', 0, 0, 0, pid, bval))
    m.uc.mem_write(ncell, struct.pack('<I', inp.get('nfrom', 0x11)))
    m.uc.mem_write(pcell, struct.pack('<I', buf))
    m.uc.mem_write(dcell, struct.pack('<I', inp.get('d', 8)))
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(chitin + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(chitin + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    m.uc.mem_write(game + EXE_OFF['object_game'], struct.pack('<I', game))
    m.uc.mem_write(game + EXE_OFF['msettings'], bytes(8))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0,
             masks=None):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'inline_ok': not compared, 'default': {'ret': ret},
                    **({'arg_masks': masks} if masks else {})})

    # COMPARED full-path callee: the single SetPlayerReady record
    # (receiver game+0x1bb2 computed in compiled code on both sides,
    # playerID/bValue/bFlush lanes at BOOLEAN width).
    stub('CMultiplayerSettings::SetPlayerReady', 'spr_' + side,
         'thiscall', 3, 0xC, compared=True,
         masks=[None, None, 0xFF, 0xFF])
    if not exe:
        # exe INLINES the guards as byte reads [chitin+0x1032/0x1033];
        # ours calls them -- per-set rets carry the same guard bytes
        # (c42b2b0 pattern).
        stub('CNetwork::GetSessionOpen', 'gsessopen_ours', 'thiscall',
             0, 0, ret=inp.get('so', 0))
        stub('CNetwork::GetSessionHosting', 'gsesshost_ours', 'thiscall',
             0, 0, ret=inp.get('sh', 0))
        # exe INLINES GetObjectGame/GetMultiplayerSettings; ours calls
        # both -- rets make the SetPlayerReady receiver lane
        # game+0x1BB2 on ours too (c42b5e0 pattern).
        stub('CBaldurChitin::GetObjectGame', 'gobjgame_ours',
             'thiscall', 0, 0, ret=game)
        stub('CInfGame::GetMultiplayerSettings', 'gms_ours', 'thiscall',
             0, 0, ret=game + EXE_OFF['msettings'])
    return m


CASE = {
    'name': 'CBaldurMessage::OnSettingsPlayerReadySet',
    'short': 'CBaldurMessage OnSettingsPlayerReadySet',
    'exe': 0x42B850,
    'ours': ('map', '?OnSettingsPlayerReadySet@CBaldurMessage'
                    '@@QAEEHPAEI@Z'),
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
        'gobjgame_ours': ('map', '?GetObjectGame@CBaldurChitin'
                                 '@@QAEPAVCInfGame@@XZ'),
        'gms_ours': ('map', '?GetMultiplayerSettings@CInfGame'
                            '@@QAEPAVCMultiplayerSettings@@XZ'),
        'spr_orig': 0x518390,
        'spr_ours': ('map', '?SetPlayerReady@CMultiplayerSettings'
                            '@@QAEXIEE@Z'),
    },
    'returns': 'u8',  # exe mangle ret E (BOOLEAN) -- AL only; exe FALSE
    # path leaves dead high EAX bits (chitin ptr) above `xor al,al` so a
    # u32 compare would read fixture-address garbage as the return.
    'vptr_norm': True,
}


SETS = {
    'closed': dict(so=0, sh=0, d=8),
    'not_hosting': dict(so=1, sh=0, d=8),
    'bad_size': dict(so=1, sh=1, d=7),
    'ok': dict(so=1, sh=1, d=8, pid=0x33, bval=1),
    'ok_zero': dict(so=1, sh=1, d=8, pid=0, bval=0),
}
