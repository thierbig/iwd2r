"""0x42B5E0 CBaldurMessage::OnSettingsPermissionSet(int nMsgFrom, BYTE*
pMessage, DWORD dwSize) (thiscall, returns BOOL in full EAX).

Evidence docs/evidence/42B5E0.md (built here); survey task-225 row 4.
Exe body 0x42b5e0..0x42b6f3 (frameless, ret 0xc, five exits: four
`xor eax,eax / ret 0xc` FALSEs and the success tail `mov eax,1`):
guard 1 `mov cl,[eax+0x1032] / test` (GetSessionOpen) je -> FALSE;
guard 2 `cmp byte [eax+0x1033],1` (GetSessionHosting == TRUE)
jne 0x42b62a to the client arm.  Hosting arm 0x42b5fd: eax =
[[0x8cf6dc]+0x1c54] (inlined GetObjectGame), edx = [esp+4] (nMsgFrom),
ecx = byte [0x84c539] = 6 (= CGamePermission::LEADER, verified in the
image), push ecx / push edx, receiver lea ecx,[eax+0x1bb2], call
0x517fe0 -- CMultiplayerSettings::GetPermission(INT, INT) (thiscall,
2 stack args pop 8); test al, jne 0x42b659 to the shared tail, else
FALSE.  Client arm 0x42b62a: INLINES GetHostPlayerID against
net = chitin+0x952 ([net+0x78e] host index, -1 -> eax = 0, else
[net+hidx*4+0x74e]), push 0 / push eax, call 0x7a7320 --
CNetwork::FindPlayerLocationByID(UINT, BOOL) (pop 8, receiver
chitin+0x952); `cmp [esp+4],eax` -- nMsgFrom vs returned location,
jne -> FALSE.  Shared tail: `mov eax,[0x85e670]` = 3 (=
CNetwork::SPEC_MSG_HEADER_LENGTH, verified in the image),
`lea ecx,[eax+9]` = 12, cmp dwSize -> je or FALSE.  Payload parse at
pMessage+3 (esi = playerID), +7 (ebx = nPermission), +11 (dl =
bValue); playerID != 0 -> edi = 0x7a7320(playerID, 0) else edi = -1
(or edi,-1).  0x42b6a5 `mov ecx,[0x8cf6d8]`; 0x42b6ab `cmp esi,
[ecx+0x104c]` -- the PAYLOAD playerID vs CNetwork::m_idLocalPlayer
(chitin+0x952+0x6fa = +0x104c); esi reloaded from [esp+0x10] -- the
exe spilled bValue into the dead nMsgFrom arg slot at 0x42b685
(`mov byte [esp+0x10],dl`) and reloads (nMsgFrom & ~0xff) | bValue =
bValue since nMsgFrom <= 5, equivalent to ours' direct spelling; jne
0x42b6d0 skips the self arm.  Self arm 0x42b6b7: receiver
[[0x8cf6dc]+0x1c54]+0x1baa (CInfGame::m_singlePlayerPermissions),
push bValue / push nPermission, call 0x4c8aa0 --
CGamePermission::SetSinglePermission(INT, BOOLEAN) (pop 8, void).
Tail 0x42b6d0: receiver [game]+... +0x1bb2 (CMultiplayerSettings),
push 1 / push bValue / push nPermission / push edi (nPlayerToFind),
call 0x518050 -- CMultiplayerSettings::SetPermission(INT, INT,
BOOLEAN, BOOLEAN) (pop 0x10, void); pop edi/esi/ebx; eax = 1;
ret 0xc.

Ours (src/CMessage.cpp:1418-1478, map
?OnSettingsPermissionSet@CBaldurMessage@@QAEHHPAEI@Z, address comment
// 0x42B5E0): same shape -- the same two guards as CALLS
(?GetSessionOpen@CNetwork@@QAEEXZ / ?GetSessionHosting@CNetwork@
@@QAEEXZ), GetPermission (?GetPermission@CMultiplayerSettings@@QAEEH
H@Z, // 0x517FE0 verified src/CMultiplayerSettings.cpp:455) in the
hosting arm, GetHostPlayerID (?GetHostPlayerID@CNetwork@@QAEIXZ) +
FindPlayerLocationByID (?FindPlayerLocationByID@CNetwork@@QAEHIE@Z,
// 0x7A7320 verified src/CNetwork.cpp:2092) in the client arm,
g_pBaldurChitin->GetObjectGame()
(?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ) ->
m_singlePlayerPermissions.SetSinglePermission
(?SetSinglePermission@CGamePermission@@QAEXHE@Z, // 0x4C8AA0
src/CGamePermission.cpp:56) and ->GetMultiplayerSettings()
(?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ)
->SetPermission (?SetPermission@CMultiplayerSettings@@QAEXHHEE@Z,
// 0x518050 src/CMultiplayerSettings.cpp:469).

FIXED (commit 48def30f9): ours gated the local SetSinglePermission on
`nPlayerToFind == m_idLocalPlayer` where the exe compares the PAYLOAD
playerID (0x42b6ab above).  Under a non-identity id -> location map a
self-target message fired the local permission write on the exe but
not on ours; the operand is now playerID.  Sets host_self_ident /
host_self_nonident pin the difference: the SetSinglePermission call
fires on BOTH sides regardless of what FindPlayerLocationByID rets
(identity or not), and SetPermission still rides the FPBL ret as
nPlayerToFind -- so the compared lanes key on playerID exactly like
the exe.

Divergences, all absorbed by the stub net: (1) the exe INLINES both
session getters as byte reads while ours CALLS them -- ours-only
absorbed stubs whose per-set rets carry the same guard bytes the exe
reads from the planted chitin block (c42b420 pattern); (2) the exe
INLINES GetHostPlayerID as the [net+0x78e] / [net+idx*4+0x74e] walk
while ours CALLS it -- ours-only absorbed stub retting the same
planted ID; (3) the exe INLINES GetObjectGame + GetMultiplayerSettings
while ours CALLS both -- ours-only absorbed stubs retting the same
planted addresses (ours' CInfGame offsets verified equal to the exe's
via our_offsets: m_singlePlayerPermissions 7082 = 0x1baa, so both
sides' SetSinglePermission receivers land on game+0x1baa).

Stub net: COMPARED, same rec name both sides --
CNetwork::FindPlayerLocationByID (exe 0x7a7320 / ours map QAEHIE@Z,
thiscall 2 stack args pop 8; called by the client arm AND the payload
arm on full client paths -- records accumulate in the same order both
sides; per-set ret carries the location; BOOL arg lane masked at BYTE
width -- ours declares E so VC6 may push garbage high bits, exe pushes
a clean `push 0`), CMultiplayerSettings::GetPermission (exe
0x517fe0 / ours map QAEEHH@Z, thiscall 2 stack args pop 8; per-set ret
drives the hosting gate; test al reads only AL),
CGamePermission::SetSinglePermission (exe 0x4c8aa0 / ours map QAEXHE@
Z, thiscall 2 stack args pop 8, void, BOOLEAN arg masked at BYTE
width) and CMultiplayerSettings::SetPermission (exe 0x518050 / ours
map QAEXHHEE@Z, thiscall 4 stack args pop 0x10, void, both BOOLEAN
arg lanes masked at BYTE width) -- so the full-path call stream (the
SetSinglePermission fire/no-fire keyed on playerID, the
SetPermission(nPlayerToFind, nPermission, bValue, TRUE) tail, the
gate and sender-check rets) is the measured surface.

Fixture: this = blk_alloc(0xF8) zero-filled (neither body reads or
writes it); chitin = blk_alloc(0x1100) planted into the g_pChitin
slot on BOTH sides (exe literal 0x8CF6D8 / ours map
?g_pChitin@@3PAVCChitin@@A) with [chitin+0x1032] = so,
[chitin+0x1033] = sh, m_idLocalPlayer = 0x2C at [chitin+net+lp]
(exe: net 0x952 / lp 0x6fa -- the 0x104c compare; ours: both resolved
live via layout.our_offsets from the build PDB -- cNetwork 2386 /
m_idLocalPlayer 1786, same 0x104c landing), [chitin+0x952+0x78e] =
hidx and host ID 0x11 at [chitin+0x952+0x74e+hidx*4]; game =
blk_alloc(0x1100) planted into the g_pBaldurChitin slot (exe literal
0x8CF6DC / ours map) with [game+0x1C54] = game for the exe's inlined
GetObjectGame and game+0x1bb2 zero-filled (stubbed receiver, bytes
never read); buf = blk_alloc(16) carrying the 12-byte message: the
3-byte header (bytes never read -- both bodies skip it), playerID at
+3, nPermission 2 at +7, bValue 1 at +11; nMsgFrom / pMessage /
dwSize (12, or the bad_size set's 11) planted in 4-byte cells pushed
as 'val' args (c42b420 pattern).  BLK_PTR reset at the top keeps
every plant at identical addresses across the two build() calls;
this_init is re-snapshotted after the fill (c40dba0 pattern).

Sets (9) -- the guard matrix, every FALSE exit, and the self-arm
playerID keying:
closed              so=0 -> FALSE at guard 1
host_gate0          so=1 sh=1 gpret=0 -> FALSE at the LEADER gate
host_ok             so=1 sh=1 gpret=1, playerID=0x33 -> TRUE +
                    SetPermission(fpib=5, ...)
client_wrong_from   so=1 sh=0 nMsgFrom=0x12, fpib=0x11 -> FALSE at
                    the sender compare
client_ok_other     so=1 sh=0 nMsgFrom=0x11, fpib=0x11, playerID=0x33
                    -> TRUE, no self arm, SetPermission(0x11, ...)
client_self_ident   so=1 sh=0 nMsgFrom=0x11, fpib=0x11, playerID=0x2C
                    (= m_idLocalPlayer) -> SetSinglePermission FIRES
                    both sides, SetPermission(0x11, ...)
host_self_nonident  so=1 sh=1 gpret=1, playerID=0x2C, fpib=5 != local
                    id -> SetSinglePermission still FIRES both sides
                    (the exe keys on playerID; ours post-48def30f9
                    does too -- this set DIFFs on the pre-fix operand)
playerid_zero       so=1 sh=0 sender ok, playerID=0 -> nPlayerToFind
                    = -1, no self arm, SetPermission(-1, ...)
bad_size            so=1 sh=0 sender ok, dwSize=11 -> FALSE at the
                    size check

Expected verdict EQUAL per set: compared lanes are the target return
(0/0/1/0/1/1/1/1/0), the FindPlayerLocationByID call+ret stream (zero
or two calls), the GetPermission gate ret, and the
SetSinglePermission / SetPermission call lanes; the guards, the host
table walk and the receiver arithmetic live outside the compared
lanes or ride identical planted bytes.
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033, net=0x952,
               object_game=0x1C54, msettings=0x1BB2,
               local_player=0x6FA)
HID = 0x11     # planted host player ID (the ID table entry)
LOCAL_ID = 0x2C  # planted m_idLocalPlayer on both sides


CASE = {
    'name': 'CBaldurMessage::OnSettingsPermissionSet',
    'short': 'CBaldurMessage OnSettingsPermissionSet',
    'exe': 0x42B5E0,
    'ours': ('map', '?OnSettingsPermissionSet@CBaldurMessage'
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
        'ghostid_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
        'gobjgame_ours': ('map',
                          '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame'
                          '@@XZ'),
        'gms_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame'
                     '@@QAEPAVCMultiplayerSettings@@XZ'),
        'fpib_orig': 0x7A7320,
        'fpib_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        'gp_orig': 0x517FE0,
        'gp_ours': ('map',
                    '?GetPermission@CMultiplayerSettings@@QAEEHH@Z'),
        'ssp_orig': 0x4C8AA0,
        'ssp_ours': ('map',
                     '?SetSinglePermission@CGamePermission@@QAEXHE@Z'),
        'sp_orig': 0x518050,
        'sp_ours': ('map',
                    '?SetPermission@CMultiplayerSettings@@QAEXHHEE@Z'),
    },
    'returns': 'u32',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    exe = side == 'orig'

    # ours' m_idLocalPlayer plant rides live offsets from the build PDB
    # (exe side is frozen: chitin+0x952 net, +0x6fa m_idLocalPlayer --
    # our_offsets gave 2386 / 1786, the same +0x104c landing).
    net, lp = EXE_OFF['net'], EXE_OFF['local_player']
    if not exe:
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        lp = layout.our_offsets(pdb, 'CNetwork')['m_idLocalPlayer'][0]

    # allocate ALL plants before the Machine so both sides get identical
    # addresses (BLK_PTR reset above); the writes land after __init__.
    chitin = blk_alloc(0x1100)
    game = blk_alloc(0x1100)
    this = blk_alloc(CASE['this_size'])
    buf = blk_alloc(16)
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
    m.uc.mem_write(dcell, struct.pack('<I', inp.get('dwsize', 12)))
    # the 12-byte message: 3-byte header (never read), payload at +3/7/11
    m.uc.mem_write(buf, struct.pack('<3BIIB', 0, 0, 0,
                                    inp.get('pid', 0),
                                    inp.get('nperm', 2),
                                    inp.get('bval', 1)))
    # g_pChitin / g_pBaldurChitin slots on BOTH sides (exe literal /
    # ours map); the exe's inlined guards read the planted bytes.
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(chitin + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(chitin + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    # m_idLocalPlayer: the exe compares payload playerID against it at
    # 0x42b6ab; ours (post-48def30f9) reads the same field -- plant BOTH.
    m.uc.mem_write(chitin + net + lp, struct.pack('<I', LOCAL_ID))
    # exe's inlined GetHostPlayerID: host index at [net+0x78e], the ID
    # table at [net+idx*4+0x74e] (-1 -> eax = 0, the no-host arm)
    hidx = inp.get('hidx', 2)
    m.uc.mem_write(chitin + net + 0x78e, struct.pack('<i', hidx))
    hid = 0 if hidx == -1 else HID
    m.uc.mem_write(chitin + net + 0x74e + hidx * 4, struct.pack('<I', HID))
    # ours' GetHostPlayerID stub below rets this same hid, so the
    # FindPlayerLocationByID id lane matches on both sides.
    # exe's inlined GetObjectGame reads [g_pBaldurChitin + 0x1C54];
    # game+0x1bb2 is the CMultiplayerSettings receiver both sides ride.
    m.uc.mem_write(game + EXE_OFF['object_game'], struct.pack('<I', game))
    m.uc.mem_write(game + EXE_OFF['msettings'], bytes(4))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0,
             masks=None):
        spec = {'name': name, 'kind': 'code', 'addr': addrs[key],
                'conv': conv, 'nargs': nargs, 'pop': pop,
                'inline_ok': not compared, 'default': {'ret': ret}}
        if masks is not None:
            spec['arg_masks'] = masks
        m.add_stub(spec)

    # COMPARED full-path callees (exe call sites verified in the
    # listing: GetPermission `push LEADER / push nMsgFrom` pop 8,
    # receiver game+0x1bb2; FindPlayerLocationByID `push 0 / push id`
    # pop 8, receiver chitin+0x952 -- client AND payload arm;
    # SetSinglePermission `push bValue / push nPermission` pop 8,
    # receiver game+0x1baa; SetPermission pop 0x10, receiver
    # game+0x1bb2).  arg_masks aligned to raw args (idx0 = receiver),
    # BOOLEAN lanes masked at declared BYTE width (task-216 rule).
    m.add_stub({'name': 'CNetwork::FindPlayerLocationByID',
                'kind': 'code', 'addr': addrs['fpib_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'inline_ok': False, 'arg_masks': [None, None, 0xFF],
                'default': {'ret': inp.get('fpib', HID)}})
    stub('CMultiplayerSettings::GetPermission', 'gp_' + side,
         'thiscall', 2, 8, compared=True,
         ret=inp.get('gpret', 1 if inp.get('sh', 0) else 0))
    stub('CGamePermission::SetSinglePermission', 'ssp_' + side,
         'thiscall', 2, 8, compared=True, masks=[None, None, 0xFF])
    stub('CMultiplayerSettings::SetPermission', 'sp_' + side,
         'thiscall', 4, 0x10, compared=True,
         masks=[None, None, None, 0xFF, 0xFF])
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
    'closed':            dict(so=0, sh=0),
    'host_gate0':        dict(so=1, sh=1, gpret=0),
    'host_ok':           dict(so=1, sh=1, gpret=1, pid=0x33, fpib=5),
    'client_wrong_from': dict(so=1, sh=0, nfrom=HID + 1, fpib=HID),
    'client_ok_other':   dict(so=1, sh=0, pid=0x33, fpib=HID),
    'client_self_ident': dict(so=1, sh=0, pid=LOCAL_ID, fpib=HID),
    'host_self_nonident': dict(so=1, sh=1, gpret=1, pid=LOCAL_ID, fpib=5),
    'playerid_zero':     dict(so=1, sh=0, pid=0, fpib=HID),
    'bad_size':          dict(so=1, sh=0, dwsize=11),
}
