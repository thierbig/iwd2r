"""CBaldurMessage::OnSettingsCharacterReadySet -- differential emu.

exe 0x42bd50 (CBaldurMessage::OnSettingsCharacterReadySet,
src/CMessage.cpp:1719) vs ours
?OnSettingsCharacterReadySet@CBaldurMessage@@QAEHHPAEI@Z.

Decoded exe path (fresh disasm 0x42bd50..0x42bea9): guards test
[chitin+0x1032] (GetSessionOpen) -> FALSE epilogue 0x42bd79, then
test [chitin+0x1033] `jne 0x42bddb` -- HOST path SKIPS the location
gate and runs only: size gate (0x42bddb: [0x85e670] = 3
(SPEC_MSG_HEADER_LENGTH) `lea ecx,[eax+5]` = 8 vs dwSize), payload
(0x42be01: ecx = pMessage, slot = [ecx+3] INT, bValue = byte
[ecx+7]), CCBP gate.  NON-HOST path falls through 0x42bd9d to the
location gate ONLY: inlined GetHostPlayerID -- idx =
[chitin+0x952+0x78e], hostid = [chitin+0x952+idx*4+0x74e] (-1 idx ->
hostid 0) -- push 0 / push hostid / call 0x7a7320
FindPlayerLocationByID(hostid, FALSE); == edi (nMsgFrom) else FALSE.
CCBP gate (0x42be0c): game = [[0x8cf6dc]+0x1c54], lea
ecx,[eax+0x1bb2], push esi (slot), `mov byte [esp+0x28],dl` -- the
bValue byte is spilled into the dwSize ARG SLOT (the push esi makes
[esp+0x28] land on dwSize's home) -- call 0x5186c0
GetCharacterControlledByPlayer(slot); != nMsgFrom -> FALSE.  Apply
(0x42be41): `mov edx,[esp+0x24]` RELOADS the dwSize slot -- low byte
now bValue, and the size gate pins dwSize == 8 so the dword reload
is bValue exactly -- push 1 / push edx / push esi / call 0x518a70
SetCharacterReady(slot, bReady, TRUE) pop 0xc.  Tail: temp CString("")
ctor 0x7fcc88 (into the dead pMessage arg slot), SendFullSettingsTo
Clients(&temp) 0x42b2b0, dtor 0x7fcc1a; `mov eax,1` / `xor eax,eax`
ret 0xc (full-EAX writes -> u32).

ours (src/CMessage.cpp:1720) matches shape with no fix: same guard
split (location gate inside `if (!GetSessionHosting())`), same size
gate SPEC_MSG_HEADER_LENGTH + sizeof(INT) + sizeof(BOOLEAN) = 8,
payload slot @ p+3 / bValue @ p+7, same
GetCharacterControlledByPlayer != nMsgFrom deny, SetCharacterReady
(slot, bValue, TRUE), SendFullSettingsToClients(CString("")) tail.

Fixture: this = blk_alloc(0xF8) zero-filled (receiver only); chitin =
blk_alloc(0x1100) planted into g_pChitin on BOTH sides (exe literal
0x8CF6D8 / ours map) with [chitin+0x1032] = so, [chitin+0x1033] = sh,
[chitin+0x952+0x78e] = hidx 2, [chitin+0x952+0x74e+8] = HOSTID 0x44;
g_pBaldurChitin slot (0x8CF6DC / ours map) planted with `game` and
[game+0x1c54] = game (self-pointer makes exe's inlined GetObjectGame
resolve to `game`, c42b850 pattern); [game+0x1bb2] (msettings) zeroed
-- stubbed receivers only.  Message blob = 8 bytes: 3-byte SPEC
header (0x4d type, 0x72 subtype) + pack('<iB', slot 3, bValue 1);
nMsgFrom = 6, dwSize = 8 (15 on bad_size sets); all three args pushed
by CONTENT ('val').

COMPARED stubs: CMultiplayerSettings::GetCharacterControlledByPlayer
(thiscall 1 pop 4; per-set scalar ret carries the deny/pass outcome),
CMultiplayerSettings::SetCharacterReady (thiscall 3 pop 0xc; the two
BOOLEAN args arrive as dirty dwords -- masks 0xFF; slot/bReady lanes
are the flip witnesses), CNetwork::FindPlayerLocationByID (thiscall 2
pop 8; bool arg masked; fires AT MOST ONCE per run -- the location
gate only; per-set scalar ret, a ret == nMsgFrom passes),
CBaldurMessage::SendFullSettingsToClients (thiscall 1 pop 4; the
CString& lane is each side's stack temp -- masked).  ABSORBED both
sides: CString ctor/dtor around the tail call.
ours-only absorbed: GetSessionOpen/GetSessionHosting (exe inlines the
guard bytes), GetObjectGame/GetMultiplayerSettings (exe inlines the
chain, rets make the CCBP/SCR receiver lane game+0x1bb2),
GetHostPlayerID (exe inlines the table walk; ret HOSTID).

Sets (9) -- guard matrix, both FALSE arms, the host-skip witness and
the SCR arg flips:
closed            so=0 sh=0                    -> FALSE at guard 1
nonhost_wrong_loc so=1 sh=0 fplbi=7            -> 7 != 6, FALSE at
   the location gate -- NO SCR, NO SFTC
bad_size_nonhost  so=1 sh=0 fplbi=6 d=15       -> gate pass, FALSE at
   the size gate
host_deny         so=1 sh=1 gccbp=0            -> FALSE at the CCBP
   gate -- FPLBI ZERO records (host skips the location gate)
bad_size_host     so=1 sh=1 d=15               -> FALSE at the size
   gate; CCBP never fires
ok_host           so=1 sh=1 gccbp=6            -> SCR(3, 1, 1) + SFTC,
   TRUE -- full host path
ok_nonhost        so=1 sh=0 fplbi=6 gccbp=6    -> full NON-host path
   (location gate passes 6 == 6), SCR(3, 1, 1), TRUE
ok_zero           so=1 sh=1 gccbp=6 slot=0 bval=0 -> SCR(0, 0, 1) --
   slot/bReady lane flip vs ok_host
deny_nonhost      so=1 sh=0 fplbi=6 gccbp=9    -> location gate passes,
   9 != 6 at the CCBP gate -- proves gate ORDER location-then-CCBP

Expected verdict EQUAL per set: compared lanes are the target return
and the compared call stream (ok_zero vs ok_host flips the SCR
slot/bReady lanes; host_deny vs ok_nonhost flips how many FPLBI calls
each side runs; deny_nonhost vs nonhost_wrong_loc flips which gate
kills the non-host path).
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033, net=0x952,
               object_game=0x1C54, msettings=0x1BB2,
               host_idx=0x78E, host_tbl=0x74E)
HOSTID = 0x44   # planted CNetwork host-player id (arg lane, both sides)
NMSG_FROM = 6   # nMsgFrom arg on every set
SPEC_HDR = 3    # exe image [0x85e670]; ours CNetwork::SPEC_MSG_HEADER_LENGTH

CASE = {
    'name': 'CBaldurMessage::OnSettingsCharacterReadySet',
    'short': 'CBaldurMessage OnSettingsCharacterReadySet',
    'exe': 0x42BD50,
    'ours': ('map', '?OnSettingsCharacterReadySet@CBaldurMessage'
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
        'gccbp_orig': 0x5186C0,
        'gccbp_ours': ('map', '?GetCharacterControlledByPlayer'
                              '@CMultiplayerSettings@@QAEHH@Z'),
        'scr_orig': 0x518A70,
        'scr_ours': ('map', '?SetCharacterReady@CMultiplayerSettings'
                            '@@QAEXHEE@Z'),
        'fplbi_orig': 0x7A7320,
        'fplbi_ours': ('map', '?FindPlayerLocationByID@CNetwork'
                              '@@QAEHIE@Z'),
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
                 # payload reads [ecx+3/7] would land in the cells.
                 ('dwSize', dcell, 4, 'val')])

    bval = inp.get('bval', 1)
    slot = inp.get('slot', 3)
    payload = struct.pack('<iB', slot, bval)
    assert SPEC_HDR + len(payload) == 8  # ours' size gate / exe 5+3

    m.uc.mem_write(this, bytes(CASE['this_size']))
    m.uc.mem_write(blob, struct.pack('<3B', 0x4D, 0x72, 0) + payload)
    m.uc.mem_write(ncell, struct.pack('<I', inp.get('nfrom', NMSG_FROM)))
    m.uc.mem_write(pcell, struct.pack('<I', blob))
    m.uc.mem_write(dcell, struct.pack('<I', inp.get('d', 8)))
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

    # COMPARED full-path callees.  GetCharacterControlledByPlayer:
    # per-set scalar ret is the deny/pass outcome (== nMsgFrom passes).
    # SetCharacterReady: the exe spills bValue into the dwSize arg slot
    # and reloads it as a dword (== bValue because the size gate pins
    # dwSize == 8) and pushes TRUE=1 clean -- masks 0xFF cover any
    # residual dirty highs on the BOOLEAN pushes; slot/bReady lanes
    # carry the ok_zero flip.
    stub('CMultiplayerSettings::GetCharacterControlledByPlayer',
         'gccbp_' + side, 'thiscall', 1, 4, compared=True,
         ret=inp.get('gccbp', NMSG_FROM))
    stub('CMultiplayerSettings::SetCharacterReady', 'scr_' + side,
         'thiscall', 3, 0xc, compared=True,
         # raw args: receiver, slot, bReady, bFlush -- the two BOOLEAN
         # pushes arrive dword-width on both sides.
         masks=[None, None, 0xFF, 0xFF])
    # FindPlayerLocationByID fires AT MOST ONCE per run (location gate,
    # non-host sets only; host sets skip it entirely).  A ret equal to
    # nMsgFrom passes the gate.
    stub('CNetwork::FindPlayerLocationByID', 'fplbi_' + side,
         'thiscall', 2, 8, compared=True,
         ret=inp.get('fplbi', NMSG_FROM), masks=[None, None, 0xFF])
    # SendFullSettingsToClients(&temp): the CString& lane is each
    # side's own stack temp (exe reuses the dead pMessage arg slot,
    # ours uses its own frame temp) -- mask it; the firing + receiver
    # lane stay compared.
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
        # both -- rets make the CCBP/SCR receiver lane game+0x1BB2 on
        # ours too (c42b5e0 pattern).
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
    'nonhost_wrong_loc': dict(so=1, sh=0, fplbi=7),
    'bad_size_nonhost':  dict(so=1, sh=0, fplbi=NMSG_FROM, d=15),
    'host_deny':         dict(so=1, sh=1, gccbp=0),
    'bad_size_host':     dict(so=1, sh=1, gccbp=NMSG_FROM, d=15),
    'ok_host':           dict(so=1, sh=1, gccbp=NMSG_FROM),
    'ok_nonhost':        dict(so=1, sh=0, fplbi=NMSG_FROM,
                              gccbp=NMSG_FROM),
    'ok_zero':           dict(so=1, sh=1, gccbp=NMSG_FROM,
                              slot=0, bval=0),
    'deny_nonhost':      dict(so=1, sh=0, fplbi=NMSG_FROM, gccbp=9),
}
