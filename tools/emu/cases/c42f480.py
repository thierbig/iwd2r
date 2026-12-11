"""0x42F480 CBaldurMessage::BroadcastDemandCharacterSlotReply -- emulator case.

Shape (exe 0x42F480..0x42F751, esp-frame body base B = entry-0x1C; ours
?BroadcastDemandCharacterSlotReply@CBaldurMessage@@QAEEEHE@Z
0x674040..0x6742D4): the demand-character slot-reply broadcast.  Signature
(BOOLEAN a1, INT a2, BYTE a3), thiscall, ret 0xC.  Caller 0x63BE80
CScreenLoad::LoadGame at 0x63C223.

Flow: the inline sUnused CString ctor (exe copies the empty-global
ds:0x8C1758 content into a frame slot; ours goes through the default-ctor
stub) then the session guard -- exe byte [chitin+0x1032], ours the
GetSessionOpen stub scripted from the same input value -- zero leaves at
once (one CString dtor, ret 0xC).  a1==1 means "reply for every slot":
the a2 stack slot is overwritten with the bound 5 and the slot register
starts at 0, giving SIX iterations via the inclusive `inc; cmp; jle`
back-edge; otherwise slot := bound := a2 for exactly ONE iteration (the
`jg` loop-forever check at 42F501 is unreachable in both arms).  Each
iteration: id := [game+slot*4+0x3816] (exe; ours the same table drifted
to +0x37E8, both planted per side), or ds:0x851878 (-1, INVALID, asserted)
for slot >= 6.  GetDeny(id, THREAD_ASYNCH, &pLocal, INFINITE) on the
CGameObjectArray embed (receiver game+0x372C both, masked -- ours reaches
it via the GetObjectArray accessor; the stub writes the sprite pointer
through the &pLocal out-param so both sides can read the id): SHARED(4)/
DENIED(5) retry, SUCCESS(0) proceeds, any other value leaves to the shared
end block -- the deny-failed slot adds its progress and the outer
back-edge still runs the remaining slots (no ReleaseDeny, no player loop).
On SUCCESS: bLocal := provider==0 ? 1 : (m_idLocalPlayer [chitin+0x104C]
== [pSprite+0x62] -- exe rid offset; ours m_remotePlayerID live PDB
offset, both planted with the same rid on the same stub-fed sprite
address).  ReleaseDeny(id, THREAD_ASYNCH, INFINITE) -- ONE site, both
provider arms.  Gate: bLocal==1 or m_bIsHost [chitin+0x1033]==1 reaches
the broadcast region, otherwise the iteration jumps straight to the end
block (ReleaseDeny already ran).  Broadcast region: if bSent not yet set
and a3==1 and provider != ds:0x85E65C (SERV_PROV_NULL, asserted 0) the
provider wait is planted -- m_nWaitingReason [chitin+0x1980] = 0x4D03
(19715) and m_bWaiting [+0x197F] = 1 -- and bSent := 1 unconditionally
after the gate.  Then the player loop over ds:0x84D59C (MAX_PLAYERS,
asserted 6; ours reads its own ?MAX_PLAYERS@CMultiplayerSettings@@2EB,
asserted 6): GetPlayerID(player) twice per candidate in the exe (pid==0
skip, pid==m_idLocalPlayer skip) but ONCE in ours (the two ifs share one
call -- pure accessor, decisions identical, so the shared stub is
inline_ok and only the downstream GetPlayerName/compare/Reply calls are
strictly compared).  Candidates: inline sSendTo ctor (exe reuses the
dead a1 stack slot), GetPlayerName(player, &sSendTo), the empty-name
compare -- exe strcmp vs ours cdecl CStringCompare, recorded under ONE
name with all args masked (both pass buffer pointers; the script drives
the branch: ret==0 skips the send, non-zero sends) -- and the send
DemandCharacterSlotReply(&sSendTo, slot, 1).  The sSendTo dtor runs on
BOTH compare paths (sent and skipped).  End block (loop exit or
deny-fail leave): a3==1 adds ds:0x8518A8 (500000, asserted) to
m_nActionProgress [chitin+0x1976] -- ours adds the same 0x7A120
immediately.  Exhaust (normal loop exit only): bSent==0 and a3==1 clear
m_bWaiting [+0x197F = 0] and call CCacheStatus::InvalidateScreen (exe
recv baldur+0x1D52 vs ours +0x1DA8 drift, masked; ours reads it from
g_pBaldurChitin directly) before the single sUnused dtor; bSent!=0 or
a3!=1 goes straight to that dtor.

Divergence note: the exe leaves EAX garbage on every path (the only
caller ignores it) while ours returns TRUE -- the case declares
'returns': 'void' so EAX is not compared.

Dual-planted layout (exe listing literals vs live PDB; ours' offsets are
asserted at build time so watched writes land on the same hub addresses):
CChitin::cNetwork 0x952 (asserted), m_bIsHost -> 0x1033, m_idLocalPlayer
-> 0x104C, m_nServiceProvider -> 0x96E (asserted); cProgressBar 0x196A
(asserted) with m_nActionProgress +0xC = 0x1976, m_bWaiting +0x15 =
0x197F, m_nWaitingReason +0x16 = 0x1980 (all asserted); CBaldurChitin::
m_pObjectGame 0x1C54 (asserted), m_cCachingStatus drifts to 0x1DA8
(receiver masked, nothing read inside -- known open struct finding);
CInfGame::m_characters 0x3816 exe vs live ours; CGameSprite rid exe +0x62
vs live m_remotePlayerID ours, planted per side on the shared sprite
block.  The session byte [chitin+0x1032] is planted for the exe; ours
takes conn from the GetSessionOpen stub rets (same value).

Mechanism divergences (ours calls what the exe inlines, inline_ok):
CString default ctor, CBaldurChitin::GetObjectGame, CInfGame::
GetObjectArray (three sites: deny loop and both ReleaseDeny arms --
the exe inlines the embed load at all three), CNetwork::GetSessionOpen
(scripted from conn).  Recorded on both sides: GetDeny (with the sprite
rets_writes), ReleaseDeny, GetPlayerName, the empty-name compare
(strcmp/CStringCompare under one name), DemandCharacterSlotReply,
InvalidateScreen, ~CString (one per path + one per candidate, counts
compared).  GetPlayerID is inline_ok (exe 2x/player vs ours 1x).

Image constants asserted, never planted: 0x851878 = ff ff ff ff
(INVALID), 0x851870 = 04 (SHARED), 0x851871 = 05 (DENIED), 0x85186C = 00
(SUCCESS), 0x851873 = 00 (THREAD_ASYNCH), 0x85E65C = 00000000
(SERV_PROV_NULL), 0x8518A8 = 0007A120 (the progress increment),
0x84D59C = 06 (MAX_PLAYERS byte); ours-side: its own MAX_PLAYERS byte and
SERV_PROV_NULL dword asserted via the map.

Masks (width/stack only): GetDeny receiver 0, id/thread 0xFF (both
sides' `mov dl/cl` leaves upper bytes), &pLocal 0 (per-side frame slot,
written by rets_writes); ReleaseDeny id/thread 0xFF, INFINITE compared in
full; GetPlayerName player index compared, &sSendTo 0 (per-side frame);
empty-compare args all 0 (per-side buffer pointers); DemandCharacterSlotReply
receiver compared (this, stub-pinned), &sSendTo 0, slot/flag 0xFF;
InvalidateScreen receiver 0 (CCacheStatus embed drift); ~CString receiver
0 (per-side frame slot).

Sets cover: the single-slot reply (slot 2, rid==local); the closed guard;
slot 6 with the INVALID id (reply still sent for slot 6); "reply for all"
six-slot runs with and without the a3 progress increments; the provider==0
bLocal arm combined with the SERV_PROV_NULL wait skip; the 0x4D03
provider-wait plant; the m_bIsHost send with rid != local; the
rid!=local + not-host iteration that skips straight to the end block
(release still runs) with the bSent==0/a3==1 exhaust clear +
InvalidateScreen; the non-SUCCESS deny leave (no release, no player loop,
progress still added); SHARED/DENIED retry; a mixed six-slot run
(slot 1 deny-fails mid-run); the empty-name skip (dtor still runs); and
the pid==0 player skip (no candidate, no sSendTo dtor).  Returns void on
both sides (exe EAX garbage vs ours TRUE -- see above).
"""

import struct
from pathlib import Path
from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

CASE = {
    'name': 'CBaldurMessage::BroadcastDemandCharacterSlotReply',
    'short': 'BaldurMessage::BroadcastDemandCharacterSlotReply',
    'exe': 0x42F480,
    'ours': ('map', '?BroadcastDemandCharacterSlotReply@CBaldurMessage@@QAEEEHE@Z'),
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
        'gpn_orig': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'gpid_orig': 0x7A7220,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        # exe strcmp vs ours CStringCompare -- same recorded name (below)
        'cmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'dslr_orig': 0x42F750,
        'dslr_ours': ('map',
                      '?DemandCharacterSlotReply@CBaldurMessage@@QAEEAAVCString@@FE@Z'),
        'invscr_orig': 0x4406A0,
        'invscr_ours': ('map', '?InvalidateScreen@CCacheStatus@@QAEXXZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only: the exe inlines these (count asymmetry ok)
        'getsession_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        # image constants: asserted live, never planted
        'invalid_orig': 0x851878,
        'shared_orig': 0x851870,
        'denied_orig': 0x851871,
        'success_orig': 0x85186C,
        'asy_orig': 0x851873,
        'svp_orig': 0x85E65C,
        'proginc_orig': 0x8518A8,
        'maxp_orig': 0x84D59C,
        'maxp_ours': ('map', '?MAX_PLAYERS@CMultiplayerSettings@@2EB'),
        'svp_ours': ('map', '?SERV_PROV_NULL@CNetwork@@2HB'),
    },
    'image': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides so the stub-fed sprite address
    # and the raw receiver compares (this) land on equal addresses.  The
    # sprite block is sized for ours' live m_remotePlayerID offset (well
    # past the exe's +0x62).
    sprite = blk_alloc(0x1000)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    va1 = blk_alloc(4)
    va2 = blk_alloc(4)
    va3 = blk_alloc(4)
    # ONE shared fixture block serves chitin/baldur/game -- every watched
    # write (waiting flags, progress) lands in it and the block pool caps
    # at BLK_LO+0x8000.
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
        assert m.uc.mem_read(addrs['svp_orig'], 4) == b'\x00\x00\x00\x00'
        assert m.uc.mem_read(addrs['proginc_orig'], 4) == b'\x20\xa1\x07\x00'
        assert m.uc.mem_read(addrs['maxp_orig'], 1) == b'\x06'
    else:
        assert m.uc.mem_read(addrs['maxp_ours'], 1) == b'\x06'
        assert m.uc.mem_read(addrs['svp_ours'], 4) == b'\x00\x00\x00\x00'

    # -- per-side layout (live PDB for ours; listing literals for the exe)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        net_rel = ch['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bIsHost'][0] == 0x1033
        assert net_rel + net['m_idLocalPlayer'][0] == 0x104C
        assert net_rel + net['m_nServiceProvider'][0] == 0x96E
        prog_rel = ch['cProgressBar'][0]
        assert prog_rel == 0x196A
        cprog = layout.our_offsets(pdb, 'CProgressBar')
        assert prog_rel + cprog['m_nActionProgress'][0] == 0x1976
        assert prog_rel + cprog['m_bWaiting'][0] == 0x197F
        assert prog_rel + cprog['m_nWaitingReason'][0] == 0x1980
        baldur_off = layout.our_offsets(pdb, 'CBaldurChitin')
        assert baldur_off['m_pObjectGame'][0] == 0x1C54
        # ours' m_cCachingStatus embed DRIFTS to 0x1DA8 (exe 0x1D52); the
        # InvalidateScreen receiver is masked so the drift stays invisible
        # here (known open struct finding).
        game_off = layout.our_offsets(pdb, 'CInfGame')
        obj_off = game_off['m_cObjectArray'][0]
        gs = layout.our_offsets(pdb, 'CGameSprite')
        rid_off = gs['m_remotePlayerID'][0]
        assert rid_off < 0x1000
        ofs = dict(chars=game_off['m_characters'][0], rid=rid_off)
    else:
        ofs = dict(chars=0x3816, rid=0x62)

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))
    # the exe loads the CInfGame pointer INLINE from [g_pBaldurChitin]+0x1C54
    # (ours goes through the GetObjectGame stub instead)
    m.uc.mem_write(baldur + 0x1C54, struct.pack('<I', game))
    # exe byte reads / planted for the guard; ours takes conn from the
    # GetSessionOpen stub rets (same input value)
    m.uc.mem_write(chitin + 0x1032, struct.pack('<I', inp['conn']))
    m.uc.mem_write(chitin + 0x1033, struct.pack('<I', inp['host']))
    m.uc.mem_write(chitin + 0x104C, struct.pack('<I', inp['local']))
    m.uc.mem_write(chitin + 0x96E, struct.pack('<I', inp['provider']))
    # progress-bar fields (exe addresses; ours' asserted equal above)
    m.uc.mem_write(chitin + 0x1976, struct.pack('<I', 0))
    m.uc.mem_write(chitin + 0x197F, struct.pack('<B', 0))
    m.uc.mem_write(chitin + 0x1980, struct.pack('<I', 0))
    # per-side party-id table (exe [game+0x3816+i*4], ours [game+chars+i*4])
    for i in range(6):
        m.uc.mem_write(game + ofs['chars'] + i * 4,
                       struct.pack('<I', inp['charid']))
    # the deny-stub-fed sprite: rid planted at the per-side offset
    m.uc.mem_write(sprite + ofs['rid'], struct.pack('<I', inp['rid']))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, 0xFF, 0xFF, 0],  # BYTE id/threadNum;
                # &pObject is a per-side stack-frame slot, fed the sprite
                'rets': list(inp['deny']),
                'rets_writes': [[(2, [sprite])] for _ in inp['deny']]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['reledeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0xFF, 0xFF, None],  # INFINITE compared
                'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['gpn_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0],  # &sSendTo per-side frame slot
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString empty compare', 'kind': 'code',
                'addr': addrs['cmp_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0,
                'arg_masks': [0, 0],  # per-side buffer pointers
                # exe strcmp vs ours CStringCompare: ret 0 skips the send
                'rets': list(inp['cmp'])})
    m.add_stub({'name': 'CBaldurMessage::DemandCharacterSlotReply',
                'kind': 'code', 'addr': addrs['dslr_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, 0xFF, 0xFF],  # &sSendTo frame slot
                'default': {'ret': 0}})
    m.add_stub({'name': 'CCacheStatus::InvalidateScreen', 'kind': 'code',
                'addr': addrs['invscr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0],  # recv drifts (CCacheStatus embed)
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0],  # per-side frame slot
                'default': {'ret': 0}})
    # exe issues GetPlayerID twice per candidate, ours once (the two ifs
    # share one call) -- pure accessor, decisions identical: inline_ok.
    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': addrs['gpid_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'rets': list(inp['pid']), 'inline_ok': True})
    if side == 'ours':
        # the exe inlines these; count asymmetry is fine
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['getsession_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'rets': [inp['conn']], 'inline_ok': True})
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        for nm, ret in (('getgame_ours', game),
                        ('goa_ours', game + obj_off)):
            m.add_stub({'name': 'inline accessor ' + nm, 'kind': 'code',
                        'addr': addrs[nm], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0,
                        'default': {'ret': ret}, 'inline_ok': True})

    # -- argument plants ---------------------------------------------------
    m.set_arg('a1', 0, struct.pack('<I', inp['a1']))
    m.set_arg('a2', 1, struct.pack('<I', inp['a2']))
    m.set_arg('a3', 2, struct.pack('<I', inp['a3']))
    return m


# W covers the default single-slot reply (slot 2, rid==local, one send);
# per-set overrides below hit the other arms noted in the docstring.
W = dict(conn=1, host=0, local=2, provider=1, rid=2, charid=7,
         deny=[0], pid=[5], cmp=[1], a1=0, a2=2, a3=0)

SETS = {
    'slot-reply': dict(W),
    'closed': dict(W, conn=0),                        # guard == 0 -> leave
    'invalid-slot': dict(W, a2=6),                    # slot >= 6 -> INVALID
    'updall': dict(W, a1=1, a2=0, local=1, rid=1, deny=[0] * 6,
                   pid=[5] * 72, cmp=[1] * 6),        # six slots, six sends
    'updall-progress': dict(W, a1=1, a2=0, a3=1, local=1, rid=1,
                            deny=[0] * 6, pid=[5] * 72, cmp=[1] * 6),
    'provider0': dict(W, provider=0, a3=1),           # bLocal arm + NULL skip
    'wait-reason': dict(W, a3=1),                     # 0x4D03 plant
    'host-send': dict(W, rid=9, host=1),              # host gate send
    'nosend-tail': dict(W, a1=1, a2=0, a3=1, rid=9, deny=[0] * 6,
                        pid=[], cmp=[]),              # skip -> exhaust clear
    'deny-fail': dict(W, deny=[7], pid=[], cmp=[], a3=1),  # non-SUCCESS leave
    'deny-retry': dict(W, deny=[4, 5, 0]),            # SHARED/DENIED retry
    'deny-mixed': dict(W, a1=1, a2=0, a3=1, local=1, rid=1,
                       deny=[0, 7, 0, 0, 0, 0], pid=[5] * 72, cmp=[1] * 6),
    'cmp-empty': dict(W, cmp=[0]),                    # empty name -> skip send
    'pid-skip': dict(W, pid=[0]),                     # pid==0 -> no candidate
}
