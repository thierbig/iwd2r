"""0x42D860 CBaldurMessage::UpdateDemandCharacters -- emulator case.

Shape (exe 0x42D860..0x42DCE6, esp-frame body base B = S-16 where
S = entry-0x2C; ours ?UpdateDemandCharacters@CBaldurMessage@@QAEXEHE@Z
0x68E850..0x68EC60): the character-slot demand pump.  Signature
(void)(BYTE a1, INT a2, BYTE a3), thiscall, ret 0xC.  Exe callers
(0x4F72C9/0x51893A/0x5AC70D/0x5D796A/0x67259B) all push a3, slot, a1 and
lea ecx,[baldur+0x4888].

Flow: the session-open guard (exe inline byte [chitin+0x1032]; ours reads
the same embedding through its CNetwork member -- same address, asserted
live) being zero leaves at once (sName scope-state := -1, one CString
dtor).  a1==1 means "update all": the a2 slot is overwritten with the
bound 5 and edi starts at 0, giving SIX iterations via the inclusive
`inc edi; cmp edi,ecx; jle` back-edge; otherwise edi:=a2 and exactly ONE
iteration runs at that slot.  Each iteration: esi := [game+slot*4+0x3816]
(exe; ours the same table drifted to +0x37E8, both planted per side)
with esi := ds:0x851878 (-1, INVALID) when slot >= 6; GetDeny(id BYTE,
THREAD_ASYNCH, &pLocal, INFINITE) on the CGameObjectArray embed
(exe game+0x372C vs ours game+0x36F8, drift absorbed by the receiver
mask); SHARED(4)/DENIED(5) retry the deny, any other non-SUCCESS leaves
at once (flag stays 0, so the exhaust cleanup below is skipped);
ReleaseDeny then CMultiplayerSettings::GetCharacterControlledByPlayer
(exe recv game+0x1BB2 vs ours game+0x1BB4 drift, masked; ours reaches it
via the GetMultiplayerSettings accessor) -- a ret equal to the local
player byte [chitin+0x10DC] jumps straight to the tail.  First iteration
only (the flag byte in the a1 stack slot, zeroed in the prologue):
a3 gates the provider-wait -- a3==1 and m_nServiceProvider
[chitin+0x96E] == ds:0x85E65C (SERV_PROV_NULL, asserted 0) plants
m_nWaitingReason [chitin+0x1980] = 0x4D02 and m_bWaiting [+0x197F] = 1;
then the flag is set unconditionally.  GetPlayerName(player, &sName),
DemandCharacterSlotUpdate(slot, player), then the four-site Peek ladder:

    Peek#1 ==0 -> 42DABF guard path            (no HBM)
    Peek#1 !=0 -> HBM + m_bDisplayStale [+0x193A] = 1 + SleepEx(0x3C,0)
                  -> Peek#2 !=0 -> 42DABF guard path
                  -> Peek#2 ==0 -> 42DB51 re-demand (esi := m_nHostPlayer
                     [chitin+0x10E0] byte, GPN + Demand again)
    42DABF: guard != 1 -> 42DB17; else GetPlayerID: pid != 0 ->
            FetchSpecificMessage(&sName, 0x50, 0x75, &size) ->
            OnUpdateCharacterSlotReply(slot, msg, size) -> tail
            pid == 0 -> 42DB17
    42DB17: m_bIsHost [chitin+0x1033] != 0 -> tail; guard != 1 -> tail;
            esi == m_nHostPlayer -> tail; else re-demand -> Peek#3
    Peek#3 !=0 -> 42DC10: guard == 1 -> GetPlayerID -> pid != 0 ->
            Fetch#2 -> Reply; pid == 0 -> tail
    Peek#3 ==0 -> 42DBA2: guard != 1 -> tail; else GetPlayerID ->
            pid != 0 -> HBM#2 + SleepEx#2 -> Peek#4: !=0 -> 42DC10;
            ==0 -> loop back to 42DBA2

Tail: a3==1 adds ds:0x8518A8 (500000, asserted) to m_nActionProgress
[chitin+0x1976]; the inclusive back-edge then re-enters.  Exhaust (the
flag compare at 42DC9B -- a second identical compare at 42DCA3 is dead):
flag==1 clears m_bWaiting (+0x197F = 0) and calls
CCacheStatus::InvalidateScreen (exe recv baldur+0x1D52 vs ours +0x1DA8
drift, masked; ours via the GetBaldurMessage accessor) before the single
CString dtor; flag==0 goes straight to the dtor.

Dual-planted layout (exe listing literals vs live PDB; the case asserts
ours' offsets against the exe's at build time so the watched writes land
on the same hub addresses): CChitin::cNetwork 0x952 (same both, static
pinned), m_bConnectionEstablished 0x952+0x6E0 = 0x1032, m_bIsHost
+0x6E1 = 0x1033, m_nLocalPlayer +0x78A = 0x10DC (exe reads a byte, ours
an int -- planted as a zero-extended dword so both widths see the same
value; same for m_nHostPlayer +0x78E = 0x10E0), m_nServiceProvider
+0x1C = 0x96E; CChitin::m_bDisplayStale 0x193A (static pinned), cProgressBar
0x196A (static pinned) with m_nActionProgress +0xC = 0x1976, m_bWaiting
+0x15 = 0x197F, m_nWaitingReason +0x16 = 0x1980; CBaldurChitin::
m_pObjectGame 0x1C54, m_cCachingStatus 0x1D52, m_cBaldurMessage 0x4888
(exe literals; ours' m_pObjectGame is asserted equal, m_cCachingStatus
drifts to 0x1DA8 and m_cBaldurMessage to 0x48C4 -- both drifts absorbed
by the InvalidateScreen/HandleBlockingMessages receiver handling, a
known open struct finding); CInfGame::m_cObjectArray 0x372C exe vs
live obj_off ours, m_characters 0x3816 exe vs live chars ours,
m_multiplayerSettings 0x1BB2 exe vs live set ours (only used for the
ours-only accessor stub rets).

Mechanism divergences (ours calls what the exe inlines, all pure reads
scripted from the planted values, inline_ok): CString default ctor (exe
inlines the empty-global store), CBaldurChitin::GetObjectGame (exe loads
[baldur]+0x1C54 inline), CInfGame::GetObjectArray and GetMultiplayerSettings,
CBaldurChitin::GetBaldurMessage.  SleepEx: exe reads the kernel32 IAT
slot ds:0x84733C (hooked 'iat'); ours calls its own cdecl
?SleepEx@@YAIIH@Z wrapper (pop 0).  Recorded on both sides: GetDeny,
ReleaseDeny, GetCharacterControlledByPlayer, GetPlayerName,
DemandCharacterSlotUpdate, PeekSpecificMessage, GetPlayerID,
FetchSpecificMessage, OnUpdateCharacterSlotReply, HandleBlockingMessages,
InvalidateScreen, ~CString (exactly one per path, counts compared),
SleepEx (args 60/0 compared).

Image constants asserted, never planted: 0x851878 = ff ff ff ff (INVALID),
0x851870 = 04 (SHARED), 0x851871 = 05 (DENIED), 0x85186C = 00 (SUCCESS),
0x851873 = 00 (THREAD_ASYNCH), 0x84CF9F = 50 / 0x84CFA1 = 75 (the
Peek/Fetch message type/subtype the exe loads from globals), 0x85E65C =
00000000 (SERV_PROV_NULL), 0x8518A8 = 0007A120 (the progress increment).

Masks (width/stack only): GetDeny receiver 0 (embed drift), id and thread
0xFF (ours' `mov cl` leaves callee-clobbered upper bytes), &pLocal 0
(per-side frame slot); ReleaseDeny id/thread 0xFF, INFINITE timeout
compared in full; GetCharacterControlledByPlayer receiver 0 (settings
embed drift), slot 0xFF; GetPlayerName &sName 0 (per-side frame);
PeekSpecificMessage/FetchSpecificMessage &sName and Fetch's &size 0
(per-side frame slots), type/subtype 0xFF; Demand/Reply/GetPlayerID
receivers and scalar args compared (this and the stub-pinned msg pointer
are identical both sides); HandleBlockingMessages receiver compared
(baldur+0x4888 both, asserted); InvalidateScreen receiver 0 (CCacheStatus
embed drift); ~CString receiver 0 (per-side frame slot); SleepEx args
compared in full.

Sets cover: the closed guard; deny SHARED/DENIED retry and the non-SUCCESS
leave; the local-player exit; the main Peek#1!=0 -> HBM -> Fetch/Reply
path; "update all" six-iteration runs with and without the a3 provider
gate and progress increments; the provider-wait plant; the full re-demand
chain (pid==0 -> 42DB17 -> re-demand -> Peek#3==0 -> GetPlayerID -> HBM#2
-> Peek#4 -> Fetch#2); Peek#2==0 re-demand; the no-peek GetPlayerID
fetch; the two shutdown exits (guard!=1 and m_bIsHost) and the
same-player exit; the pid==0-after-re-demand tail; and slot>=6 with the
INVALID id.  Returns void on both sides.
"""

import struct
from pathlib import Path
from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

CASE = {
    'name': 'CBaldurMessage::UpdateDemandCharacters',
    'short': 'BaldurMessage::UpdateDemandCharacters',
    'exe': 0x42D860,
    'ours': ('map', '?UpdateDemandCharacters@CBaldurMessage@@QAEXEHE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x88,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map',
                         '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'reledeny_orig': 0x59A010,
        'reledeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'cbcp_orig': 0x5186C0,
        'cbcp_ours': ('map',
                      '?GetCharacterControlledByPlayer@CMultiplayerSettings@@QAEHH@Z'),
        'gpn_orig': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'demand_orig': 0x42DF50,
        'demand_ours': ('map', '?DemandCharacterSlotUpdate@CBaldurMessage@@QAEEFF@Z'),
        'peek_orig': 0x7A81C0,
        'peek_ours': ('map', '?PeekSpecificMessage@CNetwork@@QAEEABVCString@@EE@Z'),
        'gpid_orig': 0x7A7220,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'fetch_orig': 0x7A8060,
        'fetch_ours': ('map', '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z'),
        'reply_orig': 0x42E630,
        'reply_ours': ('map', '?OnUpdateCharacterSlotReply@CBaldurMessage@@QAEEHPAEI@Z'),
        'hbm_orig': 0x43C4A0,
        'hbm_ours': ('map', '?HandleBlockingMessages@CBaldurMessage@@QAEXXZ'),
        'invscr_orig': 0x4406A0,
        'invscr_ours': ('map', '?InvalidateScreen@CCacheStatus@@QAEXXZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # SleepEx: exe reads the kernel32 IAT slot, ours its own cdecl
        # cross-platform wrapper.
        'sleep_orig': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        # ours-only: the exe inlines these (count asymmetry ok)
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gms_ours': ('map', '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        'getbm_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        # image constants: asserted live, never planted
        'invalid_orig': 0x851878,
        'shared_orig': 0x851870,
        'denied_orig': 0x851871,
        'success_orig': 0x85186C,
        'asy_orig': 0x851873,
        'ty_orig': 0x84CF9F,
        'st_orig': 0x84CFA1,
        'svp_orig': 0x85E65C,
        'proginc_orig': 0x8518A8,
    },
    'image': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides so the raw receiver compares
    # (baldur+0x4888, this) land on equal addresses.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    va1 = blk_alloc(4)
    va2 = blk_alloc(4)
    va3 = blk_alloc(4)
    msgblk = blk_alloc(0x20)
    # ONE shared fixture block serves chitin/baldur/game -- every watched
    # write (guard bytes, waiting flags, progress, stale) lands in it and
    # the block pool caps at BLK_LO+0x8000.
    hub = blk_alloc(0x48A0)
    chitin = baldur = game = hub
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('a1', va1, 4, 'val'), ('a2', va2, 4, 'val'),
                 ('a3', va3, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['invalid_orig'], 4) == b'\xff\xff\xff\xff'
        assert m.uc.mem_read(addrs['shared_orig'], 1) == b'\x04'
        assert m.uc.mem_read(addrs['denied_orig'], 1) == b'\x05'
        assert m.uc.mem_read(addrs['success_orig'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['asy_orig'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x50'
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x75'
        assert m.uc.mem_read(addrs['svp_orig'], 4) == b'\x00\x00\x00\x00'
        assert m.uc.mem_read(addrs['proginc_orig'], 4) == b'\x20\xa1\x07\x00'

    # -- per-side layout (live PDB for ours; listing literals for the exe)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        net_rel = ch['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == 0x1032
        assert net_rel + net['m_bIsHost'][0] == 0x1033
        assert net_rel + net['m_nLocalPlayer'][0] == 0x10DC
        assert net_rel + net['m_nHostPlayer'][0] == 0x10E0
        assert net_rel + net['m_nServiceProvider'][0] == 0x96E
        assert ch['m_bDisplayStale'][0] == 0x193A
        prog_rel = ch['cProgressBar'][0]
        assert prog_rel == 0x196A
        cprog = layout.our_offsets(pdb, 'CProgressBar')
        assert prog_rel + cprog['m_nActionProgress'][0] == 0x1976
        assert prog_rel + cprog['m_bWaiting'][0] == 0x197F
        assert prog_rel + cprog['m_nWaitingReason'][0] == 0x1980
        baldur_off = layout.our_offsets(pdb, 'CBaldurChitin')
        assert baldur_off['m_pObjectGame'][0] == 0x1C54
        # ours' m_cBaldurMessage embed DRIFTS to 0x48C4 (exe 0x4888); the
        # HBM receiver compare rides the stub-pinned +0x4888 on both sides,
        # and ours reads nothing inside its own drifted embed, so the
        # divergence stays invisible here (known open struct finding).
        game_off = layout.our_offsets(pdb, 'CInfGame')
        obj_off = game_off['m_cObjectArray'][0]
        set_rel = game_off['m_multiplayerSettings'][0]
        ofs = dict(chars=game_off['m_characters'][0])
    else:
        ofs = dict(chars=0x3816)

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))
    # the exe loads the CInfGame pointer INLINE from [g_pBaldurChitin]+0x1C54
    # (ours goes through the GetObjectGame stub instead)
    m.uc.mem_write(baldur + 0x1C54, struct.pack('<I', game))
    # session guard bytes (exe byte reads; ours' BOOLEAN members -- dword
    # plants keep both widths on the same value)
    m.uc.mem_write(chitin + 0x1032, struct.pack('<I', inp['conn']))
    m.uc.mem_write(chitin + 0x1033, struct.pack('<I', inp['host']))
    # local player + host player fallback (exe bytes, ours ints: the upper
    # bytes stay zero so the dword read sees the byte's value)
    m.uc.mem_write(chitin + 0x10DC, struct.pack('<I', inp['local']))
    m.uc.mem_write(chitin + 0x10E0, struct.pack('<I', inp['fallback']))
    m.uc.mem_write(chitin + 0x96E, struct.pack('<I', inp['provider']))
    # progress-bar fields (exe addresses; ours' asserted equal above)
    m.uc.mem_write(chitin + 0x193A, struct.pack('<I', 0))
    m.uc.mem_write(chitin + 0x1976, struct.pack('<I', 0))
    m.uc.mem_write(chitin + 0x197F, struct.pack('<B', 0))
    m.uc.mem_write(chitin + 0x1980, struct.pack('<I', 0))
    # per-side party-id table (exe [game+0x3816+i*4], ours [game+chars+i*4])
    for i in range(6):
        m.uc.mem_write(game + ofs['chars'] + i * 4,
                       struct.pack('<I', inp['charid']))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, 0xFF, 0xFF, 0],  # BYTE id/threadNum;
                # &pObject is a per-side stack-frame slot
                'rets': list(inp['deny'])})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['reledeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0xFF, 0xFF, None],  # INFINITE compared
                'default': {'ret': 0}})
    m.add_stub({'name': 'CMultiplayerSettings::GetCharacterControlledByPlayer',
                'kind': 'code', 'addr': addrs['cbcp_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0xFF],  # recv drifts (settings embed)
                'rets': list(inp['cbcp'])})
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['gpn_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0],  # &sName per-side frame slot
                'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurMessage::DemandCharacterSlotUpdate',
                'kind': 'code', 'addr': addrs['demand_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFF, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::PeekSpecificMessage', 'kind': 'code',
                'addr': addrs['peek_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, 0xFF, 0xFF],  # &sName frame slot
                'rets': list(inp['peek'])})
    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': addrs['gpid_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'rets': list(inp['pid'])})
    m.add_stub({'name': 'CNetwork::FetchSpecificMessage', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0, 0xFF, 0xFF, 0],  # &sName/&size slots
                'rets': [msgblk],
                'rets_writes': [[(3, [inp['size']])]]})
    m.add_stub({'name': 'CBaldurMessage::OnUpdateCharacterSlotReply',
                'kind': 'code', 'addr': addrs['reply_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0xFF, None, None],  # BYTE slot;
                # msg/size are the stub-pinned fetch outputs
                'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurMessage::HandleBlockingMessages',
                'kind': 'code', 'addr': addrs['hbm_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CCacheStatus::InvalidateScreen', 'kind': 'code',
                'addr': addrs['invscr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0],  # recv drifts (CCacheStatus embed)
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0],  # &sName per-side frame slot
                'default': {'ret': 0}})
    m.add_stub({'name': 'kernel32.SleepEx',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sleep_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # the exe inlines these; count asymmetry is fine
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        for nm, ret in (('getgame_ours', game),
                        ('goa_ours', game + obj_off),
                        ('gms_ours', game + set_rel),
                        ('getbm_ours', baldur + 0x4888)):
            m.add_stub({'name': 'inline accessor ' + nm, 'kind': 'code',
                        'addr': addrs[nm], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0,
                        'default': {'ret': ret}, 'inline_ok': True})

    # -- argument plants ---------------------------------------------------
    m.set_arg('a1', 0, struct.pack('<I', inp['a1']))
    m.set_arg('a2', 1, struct.pack('<I', inp['a2']))
    m.set_arg('a3', 2, struct.pack('<I', inp['a3']))
    return m


# W covers the default demand->fetch->reply pass (Peek#1 != 0 -> HBM ->
# Peek#2 != 0 -> GetPlayerID != 0); per-set overrides below hit the other
# arms noted in the docstring.
W = dict(conn=1, host=0, local=2, fallback=9, provider=1, charid=7,
         deny=[0], cbcp=[3], peek=[1, 1], pid=[5], a1=0, a2=2, a3=0,
         size=0x1234)

SETS = {
    'slot-reply': dict(W),
    'closed': dict(W, conn=0),                       # guard == 0 -> leave
    'deny-retry': dict(W, deny=[4, 5, 0]),           # SHARED/DENIED retry
    'deny-fail': dict(W, deny=[7], peek=[], pid=[]),  # non-SUCCESS leave
    'me-exit': dict(W, cbcp=[2], peek=[], pid=[]),   # CBCP == local player
    'updall': dict(W, a1=1, local=1, cbcp=[3] * 6, deny=[0] * 6,
                   peek=[1] * 12, pid=[5] * 6),      # six slots, one cleanup
    'updall-progress': dict(W, a1=1, a3=1, local=1, cbcp=[3] * 6,
                            deny=[0] * 6, peek=[1] * 12, pid=[5] * 6),
    'wait-reason': dict(W, a3=1, provider=0),        # provider-wait plant
    're-demand-chain': dict(W, peek=[0, 0, 1], pid=[0, 5, 5]),
    'shutdown-exit': dict(W, conn=2, host=0, peek=[0], pid=[]),
    'host-shutdown': dict(W, conn=2, host=1, peek=[0], pid=[]),
    'sameplayer-exit': dict(W, host=0, fallback=7, peek=[0], pid=[0]),
    'nopeek-fetch': dict(W, peek=[0], pid=[5]),      # Peek#1==0 -> Gpid hit
    'peek2-miss': dict(W, peek=[1, 0, 1], pid=[5]),  # Peek#2==0 -> 42DB51
    'redemand-pid0': dict(W, peek=[0, 0], pid=[0, 0]),
    'invalid-slot': dict(W, a2=6),                   # slot >= 6 -> INVALID
}
