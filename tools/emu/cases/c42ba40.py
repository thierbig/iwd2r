"""CBaldurMessage::OnSettingsCharacterControlSet -- differential emu.

exe 0x42ba40 (CBaldurMessage::OnSettingsCharacterControlSet,
src/CMessage.cpp:1614) vs ours
?OnSettingsCharacterControlSet@CBaldurMessage@@QAEHHPAEI@Z.

Decoded exe path (fresh disasm 0x42ba40..0x42bbff): guards test
[chitin+0x1032] (GetSessionOpen) -> FALSE epilogue 0x42ba69, then
[chitin+0x1033] == 1 `jne 0x42bac8` -- HOST path runs ONLY the
GetPermission gate: game = [[0x8cf6dc]+0x1c54], leader byte
`mov cl,[0x84c539]` (CGamePermission::LEADER = 6, ours
src/CGamePermission.cpp:21), lea ecx,[eax+0x1bb2], call 0x517fe0
GetPermission(nMsgFrom, LEADER); `test al,al` pass jumps STRAIGHT to
the size gate 0x42bb08 (0x42bac8 is reached ONLY from the non-host
jne).  NON-HOST path runs ONLY the location gate: inlined
GetHostPlayerID -- idx = [chitin+0x952+0x78e],
hostid = [chitin+0x952+idx*4+0x74e] -- push 0 / push hostid / call
0x7a7320 FindPlayerLocationByID(hostid, FALSE); == [esp+0x1c]
(nMsgFrom) else FALSE.  Size gate: [0x85e670] = 3
(SPEC_MSG_HEADER_LENGTH) `lea ecx,[eax+0xa]` = 13 vs dwSize.  Payload
(ecx = pMessage): slot = [ecx+3], playerID = [ecx+7], bFlush =
byte [ecx+11] (0x42bb3c), bCharacterUpdate = byte [ecx+12]
(0x42bb43); the two bytes spill into dead caller arg slots
(`mov byte [esp+0x2c/0x24],al/dl`) and the SetCharacterControlledBy
Player arg pushes reload full dirty dwords -- callee reads bytes only
(arg_masks 0xFF normalize).  FindPlayerLocationByID(playerID, FALSE)
unconditional; playerID != 0 AND ret != -1 -> SCCBP(slot, ret,
bFlush, bCharacterUpdate) 0x518710 pop 0x10, else SCCBP(slot, -1,
...); temp CString("") ctor 0x7fcc88, SendFullSettingsToClients(&temp)
0x42b2b0, dtor 0x7fcc1a; `mov eax,1` / `xor eax,eax` ret 0xc (full-EAX
writes -> u32).

ours (src/CMessage.cpp:1615) post-fix matches shape: hosting branch
contains only the GetPermission gate, location gate in the else;
payload reads slot/playerID/bFlush/bCharacterUpdate at 3/7/11/12
(BOOLEAN at 11 and 12 -- the pre-fix INT bFlush read pushed
bCharacterUpdate to p+15, past the 13-byte message); same size gate
3+4+4+1+1 = 13, same conditional, same SCCBP + SendFullSettingsTo
Clients(CString("")) tail.

Fixture: this = blk_alloc(0xF8) zero-filled (receiver only); chitin =
blk_alloc(0x1100) planted into g_pChitin on BOTH sides (exe literal
0x8CF6D8 / ours map) with [chitin+0x1032] = so, [chitin+0x1033] = sh,
[chitin+0x952+0x78e] = hidx 2, [chitin+0x952+0x74e+8] = HOSTID 0x44;
g_pBaldurChitin slot (0x8CF6DC / ours map) planted with `game` and
[game+0x1c54] = game (self-pointer makes exe's inlined GetObjectGame
resolve to `game`, c42b850 pattern); [game+0x1bb2] (msettings) zeroed
-- stubbed receivers only.  Message blob = 13 bytes: 3-byte
SPEC header (0x4d type, 0x63 subtype) + pack('<iiBB', slot 3, pid,
bFlush 1, bCharUpdate); nMsgFrom = 6, dwSize = 13 (15 on bad_size
sets); all three args pushed by CONTENT ('val').

COMPARED stubs: CMultiplayerSettings::GetPermission (thiscall 2 pop 8;
LEADER pushed as a dirty ecx dword on the exe -- mask 0xFF; per-set
scalar ret), CNetwork::FindPlayerLocationByID (thiscall 2 pop 8; bool
arg masked; scripted per-set 'rets' -- the ONLY stub that can fire
twice: non-host sets consume [gate_ret, payload_ret], host sets only
[payload_ret]), CMultiplayerSettings::SetCharacterControlledByPlayer
(thiscall 4 pop 0x10; the two BOOLEAN args arrive as dirty dwords on
the exe -- masks 0xFF; the found vs not-found arm flip is its arg1
lane 9 / -1), CBaldurMessage::SendFullSettingsToClients (thiscall 1
pop 4; the CString& lane is each side's stack temp -- masked).
ABSORBED both sides: CString ctor/dtor around the tail call.
ours-only absorbed: GetSessionOpen/GetSessionHosting (exe inlines the
guard bytes), GetObjectGame/GetMultiplayerSettings (exe inlines the
chain, rets make the receiver lane game+0x1bb2), GetHostPlayerID (exe
inlines the table walk; ret HOSTID).

Sets (9) -- guard matrix, both FALSE arms, both dirty-arg arms and the
SCCBP player-resolution flip triple:
closed            so=0 sh=0                       -> FALSE at guard 1
not_hosting       so=1 sh=0 fret=[6,9]            -> location gate
   pass (6 == nMsgFrom), SCCBP(3, 9, 1, 0), SSM sent, TRUE
nonhost_wrong_loc so=1 sh=0 fret=[7]              -> 7 != 6, FALSE at
   the location gate -- NO SCCBP, NO SSM
bad_size_nonhost  so=1 sh=0 fret=[6] d=15         -> gate pass, FALSE
   at the size gate
host_deny         so=1 sh=1 gpret=0               -> FALSE at
   GetPermission -- NO location-gate FPLBI call
bad_size_host     so=1 sh=1 gpret=1 d=15          -> FALSE at the size
   gate (host arm skips the location gate entirely -- fret=[] proves
   the guard restructure)
ok_valid_player   so=1 sh=1 gpret=1 fret=[9] pid=0x22 upd=1
   -> SCCBP(3, 9, 1, 1): upd=1 is the byte-offset bug catch -- the
   pre-fix INT bFlush read made ours see bCharUpdate = 0 from p+15,
   outside the planted blob
ok_zero_player    so=1 sh=1 gpret=1 fret=[0] pid=0 -> pid == 0 arm,
   SCCBP(3, -1, 1, 0)
ok_invalid_player so=1 sh=1 gpret=1 fret=[-1] pid=0x22 -> ret == -1
   arm, SCCBP(3, -1, 1, 0) -- identical lanes to ok_zero_player
   except the FPLBI ret (0 vs -1)

Expected verdict EQUAL per set: compared lanes are the target return
and the compared call stream (ok_valid_player vs ok_invalid_player
flips the SCCBP arg1 lane; host_deny/bad_size_host vs not_hosting flip
which gate -- and how many FPLBI calls -- each side runs).
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033, net=0x952,
               object_game=0x1C54, msettings=0x1BB2,
               host_idx=0x78E, host_tbl=0x74E)
HOSTID = 0x44   # planted CNetwork host-player id (arg lane, both sides)
NMSG_FROM = 6   # nMsgFrom arg on every set
PLAYER_ID = 0x22  # pid planted in the payload on pid-bearing sets
SPEC_HDR = 3    # exe image [0x85e670]; ours CNetwork::SPEC_MSG_HEADER_LENGTH

CASE = {
    'name': 'CBaldurMessage::OnSettingsCharacterControlSet',
    'short': 'CBaldurMessage OnSettingsCharacterControlSet',
    'exe': 0x42BA40,
    'ours': ('map', '?OnSettingsCharacterControlSet@CBaldurMessage'
                    '@@QAEHHPAEI@Z'),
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
        'ghp_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
        'getp_orig': 0x517FE0,
        'getp_ours': ('map', '?GetPermission@CMultiplayerSettings'
                             '@@QAEEHH@Z'),
        'fplbi_orig': 0x7A7320,
        'fplbi_ours': ('map', '?FindPlayerLocationByID@CNetwork'
                              '@@QAEHIE@Z'),
        'sccbp_orig': 0x518710,
        'sccbp_ours': ('map', '?SetCharacterControlledByPlayer'
                              '@CMultiplayerSettings@@QAEXHHEE@Z'),
        'ssmfull_orig': 0x42B2B0,
        'ssmfull_ours': ('map', '?SendFullSettingsToClients'
                                '@CBaldurMessage@@QAEHABVCString@@@Z'),
        'csctor_orig': 0x7FCC88,
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    # exe mangle ret H (int): TRUE `mov eax,1` / FALSE `xor eax,eax`
    # are full-EAX writes, so u32 is safe (unlike BOOLEAN `xor al,al`
    # rows with dead high bits).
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
    game = blk_alloc(0x2000)
    this = blk_alloc(CASE['this_size'])
    blob = blk_alloc(0x20)
    ncell = blk_alloc(4)
    pcell = blk_alloc(4)
    dcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('nMsgFrom', ncell, 4, 'val'),
                 ('pMessage', pcell, 4, 'val'),  # 'val': cell CONTENT is
                 # the blob pointer; 'ref' would push &cell and the
                 # payload reads [ecx+3/7/11/12] would land in the cells.
                 ('dwSize', dcell, 4, 'val')])

    pid = inp.get('pid', PLAYER_ID)
    upd = inp.get('upd', 0)
    flush = 1
    slot = 3
    payload = struct.pack('<iiBB', slot, pid, flush, upd)
    assert SPEC_HDR + len(payload) == 13  # ours' size gate / exe 0xa+3

    m.uc.mem_write(this, bytes(CASE['this_size']))
    m.uc.mem_write(blob, struct.pack('<3B', 0x4D, 0x63, 0) + payload)
    m.uc.mem_write(ncell, struct.pack('<I', inp.get('nfrom', NMSG_FROM)))
    m.uc.mem_write(pcell, struct.pack('<I', blob))
    m.uc.mem_write(dcell, struct.pack('<I', inp.get('d', 13)))
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    # g_pBaldurChitin -> game with a game+0x1c54 self-pointer: exe's
    # inlined GetObjectGame ([[0x8cf6dc]+0x1c54]) resolves to `game`
    # (c42b850 pattern); ours resolves it via the gobjgame stub ret.
    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(game + EXE_OFF['object_game'], struct.pack('<I', game))
    m.uc.mem_write(game + EXE_OFF['msettings'], bytes(8))
    m.uc.mem_write(chitin + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(chitin + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    # exe INLINES GetHostPlayerID as idx=[cnet+0x78e],
    # hostid=[cnet+idx*4+0x74e]; ours calls the stub (ret HOSTID below)
    hidx = inp.get('hidx', 2)
    m.uc.mem_write(chitin + EXE_OFF['net'] + EXE_OFF['host_idx'],
                   struct.pack('<i', hidx))
    m.uc.mem_write(chitin + EXE_OFF['net'] + EXE_OFF['host_tbl'] + 4 * hidx,
                   struct.pack('<I', HOSTID))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0,
             masks=None):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'inline_ok': not compared, 'default': {'ret': ret},
                    **({'arg_masks': masks} if masks else {})})

    # COMPARED full-path callees.  GetPermission: the exe pushes LEADER
    # as a full dirty ecx dword (`mov cl,[0x84c539]`) -- mask the
    # permission arg at BYTE width; per-set scalar ret carries the
    # deny/pass outcome.  SetCharacterControlledByPlayer: the exe
    # spills bFlush/bCharacterUpdate bytes into dead caller arg slots
    # and pushes the reloaded dirty dwords -- masks 0xFF; its arg1 lane
    # (player location, 9 / -1) is the resolution flip.
    stub('CMultiplayerSettings::GetPermission', 'getp_' + side,
         'thiscall', 2, 8, compared=True, ret=inp.get('gpret', 1),
         masks=[None, None, 0xFF])
    stub('CMultiplayerSettings::SetCharacterControlledByPlayer',
         'sccbp_' + side, 'thiscall', 4, 0x10, compared=True,
         # raw args: receiver, slot, ptf, bFlush, bCharUpdate -- only
         # the two BOOLEAN pushes arrive dirty on the exe (spilled
         # bytes reloaded as dwords); slot/ptf stay full-width.
         masks=[None, None, None, 0xFF, 0xFF])
    # FindPlayerLocationByID is the one stub that can fire TWICE per run
    # (non-host: location-gate call for the inlined host id, then the
    # payload call for playerID; host sets: payload only).  Scripted
    # per-set rets consume in call order (c42b8b0 strcmp pattern);
    # a ret equal to nMsgFrom passes the location gate.
    m.add_stub({'name': 'CNetwork::FindPlayerLocationByID',
                'kind': 'code', 'addr': addrs['fplbi_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'inline_ok': False,
                'arg_masks': [None, None, 0xFF],
                'rets': list(inp.get('fret', []))})
    # SendFullSettingsToClients(&temp): the CString& lane is each
    # side's own stack temp (exe [esp+0x20] vs ours' ebp-X) -- mask it;
    # the firing + receiver lane stay compared.
    stub('CBaldurMessage::SendFullSettingsToClients', 'ssmfull_' + side,
         'thiscall', 1, 4, compared=True, ret=1, masks=[None, 0])
    # ABSORBED: both sides construct the tail-call temp CString("")
    # and destroy it on the success path only.
    stub('CString::CString(LPCTSTR)', 'csctor_' + side, 'thiscall', 1, 4)
    stub('CString::~CString', 'csdtor_' + side, 'thiscall', 0, 0)
    if not exe:
        # exe INLINES the guards as byte reads [chitin+0x1032/0x1033];
        # ours calls them -- per-set rets carry the same guard bytes
        # (c42b2b0 pattern).
        stub('CNetwork::GetSessionOpen', 'gsessopen_ours', 'thiscall',
             0, 0, ret=inp.get('so', 0))
        stub('CNetwork::GetSessionHosting', 'gsesshost_ours', 'thiscall',
             0, 0, ret=inp.get('sh', 0))
        # exe INLINES GetObjectGame/GetMultiplayerSettings; ours calls
        # both -- rets make the GetPermission/SCCBP receiver lane
        # game+0x1BB2 on ours too (c42b5e0 pattern).
        stub('CBaldurChitin::GetObjectGame', 'gobjgame_ours',
             'thiscall', 0, 0, ret=game)
        stub('CInfGame::GetMultiplayerSettings', 'gms_ours', 'thiscall',
             0, 0, ret=game + EXE_OFF['msettings'])
        # exe INLINES GetHostPlayerID (table walk planted above); ours
        # calls it -- ret HOSTID keeps the FPLBI arg lane equal.
        stub('CNetwork::GetHostPlayerID', 'ghp_ours', 'thiscall',
             0, 0, ret=HOSTID)
    return m


SETS = {
    'closed':            dict(so=0, sh=0),
    'not_hosting':       dict(so=1, sh=0, fret=[NMSG_FROM, 9]),
    'nonhost_wrong_loc': dict(so=1, sh=0, fret=[7]),
    'bad_size_nonhost':  dict(so=1, sh=0, fret=[NMSG_FROM], d=15),
    'host_deny':         dict(so=1, sh=1, fret=[], gpret=0),
    'bad_size_host':     dict(so=1, sh=1, fret=[], gpret=1, d=15),
    'ok_valid_player':   dict(so=1, sh=1, gpret=1, fret=[9],
                              pid=0x22, upd=1),
    'ok_zero_player':    dict(so=1, sh=1, gpret=1, fret=[0],
                              pid=0, upd=0),
    'ok_invalid_player': dict(so=1, sh=1, gpret=1, fret=[-1],
                              pid=0x22, upd=0),
}
