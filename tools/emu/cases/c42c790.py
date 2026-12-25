"""0x42C790 CBaldurMessage::OnSettingsJoinRequestOptionSet(INT, BYTE*, DWORD)
-> BOOL.

Client -> host "join request option changed" handler.  Guard on
session open; then the sender check splits EXCLUSIVELY on hosting:

    hosting     -> GetPermission(nMsgFrom, LEADER 6) must grant
                   (granted jumps straight to the size guard:
                   0x42C7FC -> 0x42C850, no location call)
    not hosting -> nMsgFrom must equal FindPlayerLocationByID(
                   GetHostPlayerID(), FALSE)  (0x42C7D4 jne 0x42C812,
                   inline host-id resolve 0x42C812-0x42C831, compare
                   0x42C836)

then dwSize == SPEC_MSG_HEADER_LENGTH + 1 (== 4, [0x85E670]=3 read at
0x42C850), payload byte pMessage[3] (0x42C878),
SetListenToJoinOption(payload, TRUE)  (push 1 0x42C88F, call 0x42C898), SendFullSettingsToClients(CString("")) with the temp
built by CString_Construct from "" 0x8C5CF8 (0x42C8A6, 0x7FCC88; VC6
reuses the dead argument home slots for the temp), ~CString, TRUE.
SEH frame handler 0x808768 (fs:[0] chain -- TIB-backed in the emu).

FINDING FIXED in ours (src/CMessage.cpp, this commit): ours used to run
the location check INSIDE the hosting branch as the else-arm of
!GetPermission and nothing when not hosting; the exe runs permission OR
location as exclusive alternatives.  Cited instructions: 0x42C7D4 (cmp
cl,1 / jne 0x42C812 sends NOT-hosting to the location check), 0x42C7FC
(perm granted -> 0x42C850 size guard, hosting path never calls
FindPlayerLocationByID), 0x42C812-0x42C83A (location check lives in the
not-hosting branch).

Stub map.  exe inlines the guard reads (planted chitin bytes at
+0x1032/+0x1033 and the host-id table at +0x10A0/+0x10E0 drive them);
ours calls out-of-line helpers -> absorbed inline_ok stubs scripted from
the same inp.  Compared stubs both sides: GetPermission (receiver
masked; nMsgFrom + LEADER 6 compared -- ours constant asserted == exe
byte 0x84C539), FindPlayerLocationByID (receiver masked; host id
compared -- exe computes it inline from the same planted bytes ours'
GetHostPlayerID stub returns; the FALSE arg compared at BYTE width),
SetListenToJoinOption (the state observables; payload byte
+ TRUE compared), SendFullSettingsToClients (this + temp-CString ref masked
per-side frame; the call record itself is the observable), ~CString
(temp address masked).  exe-only absorbed: CString_Construct (ours uses
the compat CString(LPCTSTR) ctor instead).

Sets cover every arm; perm = 0 in the client sets on purpose so a stray
GetPermission call on the client path flips the verdict.  Control-flow
flips: GetPermission ret 1 -> 0 (host-ok 4 compared calls vs
host-denied 1) and FindPlayerLocationByID ret 2 -> 3 (client-loc-ok 4
vs client-loc-mismatch 1); prove with --verbose record counts.  nMsgFrom
is a fixed 2; 'loc' is the stubbed FindPlayerLocationByID return.

Expected verdicts: all eight sets EQUAL -- call records, u8 return and
the compared payload byte match per side.
"""

CASE = {
    'name': 'CBaldurMessage_OnSettingsJoinRequestOptionSet',
    'short': 'onsetjoin',
    'exe': 0x42C790,
    'ours': ('map', '?OnSettingsJoinRequestOptionSet@CBaldurMessage@@QAEHHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'perm_orig': 0x517FE0,
        'perm_ours': ('map', '?GetPermission@CMultiplayerSettings@@QAEEHH@Z'),
        'fplbi_orig': 0x7A7320,
        'fplbi_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        'setopt_orig': 0x519040,
        'setopt_ours': ('map',
                        '?SetListenToJoinOption@CMultiplayerSettings@@QAEXEE@Z'),
        'sfstc_orig': 0x42B2B0,
        'sfstc_ours': ('map',
                       '?SendFullSettingsToClients@CBaldurMessage@@QAEHABVCString@@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # exe-side absorbed compiler shapes (ours spells them differently)
        'cstruct_orig': 0x7FCC88,   # CString_Construct from "" literal
        'leader_orig': 0x84C539,    # CGamePermission::LEADER (6), asserted
        'spec_orig': 0x85E670,      # SPEC_MSG_HEADER_LENGTH (3), asserted
        'baldur_orig': 0x8CF6DC,    # g_pBaldurChitin (exe inlines its reads)
        # ours-side absorbed (the exe inlines these; ours calls them)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getmps_ours': ('map',
                        '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        'ghost_ours': ('map', '?GetHostPlayerID@CNetwork@@QAEIXZ'),
        'ctorlit_ours': ('map', '??0CString@@QAE@PBD@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    b_nmsg = blk_alloc(4)
    b_pmsg = blk_alloc(4)
    b_dws = blk_alloc(4)
    pdata = blk_alloc(8)         # SPEC 3 header zeroes + payload byte
    chit = blk_alloc(0x2000)     # guards 0x1032/0x1033, cNetwork 0x952,
                                 # host-id table 0x10A0/0x10E0
    game = blk_alloc(0x40)       # CInfGame stand-in; mps = game+0x1BB2
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nmsg', b_nmsg, 4, 'val'), ('pmsg', b_pmsg, 4, 'val'),
                 ('dws', b_dws, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['leader_orig'], 1) == b'\x06'  # LEADER
        assert m.uc.mem_read(addrs['spec_orig'], 4) == \
            struct.pack('<i', 3)   # SPEC_MSG_HEADER_LENGTH
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == 0x1032
        assert net_rel + net['m_bIsHost'][0] == 0x1033
        assert net_rel + net['m_pPlayerID'][0] == 0x10A0
        assert net_rel + net['m_nHostPlayer'][0] == 0x10E0
        assert layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0] \
            == 0x1C54
        mps = layout.our_offsets(pdb, 'CInfGame')['m_multiplayerSettings'][0]
        assert mps == 0x1BB2

    # -- plants ------------------------------------------------------------
    m.set_arg('nmsg', 0, struct.pack('<I', 2))          # nMsgFrom, fixed
    m.set_arg('pmsg', 0, struct.pack('<I', pdata))
    m.set_arg('dws', 0, struct.pack('<I', inp['dsize']))
    m.uc.mem_write(pdata, bytes([0, 0, 0, inp['val'], 0, 0, 0, 0]))
    m.uc.mem_write(chit + 0x1032, bytes([inp['open']]))   # session open
    m.uc.mem_write(chit + 0x1033, bytes([inp['host']]))   # hosting
    m.uc.mem_write(chit + 0x10E0, struct.pack('<i', inp['hostnum']))
    if inp['hostnum'] >= 0:
        # exe resolves the host id inline: m_pPlayerID[hostnum]
        m.uc.mem_write(chit + 0x10A0 + 4 * inp['hostnum'],
                       struct.pack('<I', inp['hostid']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        # exe resolves the receiver inline: [g_pBaldurChitin]->m_pObjectGame
        # (0x42C7D6-0x42C7DB and 0x42C87B-0x42C885); ours calls the absorbed
        # GetObjectGame stub instead, so the plant is orig-only.  The baldur
        # chitin rides the same blob; its m_pObjectGame slot (0x1C54) gets
        # the CInfGame stand-in.
        m.uc.mem_write(addrs['baldur_orig'], struct.pack('<I', chit))
        m.uc.mem_write(chit + 0x1C54, struct.pack('<I', game))
    mps_ret = game + 0x1BB2

    # -- stubs -------------------------------------------------------------
    def stub(name, addr, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr,
             'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        d.update(kw)
        return d

    m.add_stub(stub('CMultiplayerSettings::GetPermission',
                    addrs['perm_' + side], 2, 8,
                    arg_masks=[0, None, None],       # receiver masked
                    default={'ret': inp['perm']}))
    m.add_stub(stub('CNetwork::FindPlayerLocationByID',
                    addrs['fplbi_' + side], 2, 8,
                    # receiver masked; host id compared; FALSE at BYTE width
                    arg_masks=[0, None, 0xFF],
                    default={'ret': inp['loc']}))
    m.add_stub(stub('CMultiplayerSettings::SetListenToJoinOption',
                    addrs['setopt_' + side], 2, 8,
                    arg_masks=[0, None, None],       # payload byte + TRUE compared
                    default={'ret': 0}))
    m.add_stub(stub('CBaldurMessage::SendFullSettingsToClients',
                    addrs['sfstc_' + side], 1, 4,
                    arg_masks=[0, 0],                # this + temp ref
                    default={'ret': 1}))
    m.add_stub(stub('CString::~CString', addrs['dtor_' + side], 0, 0,
                    arg_masks=[0], default={'ret': 0}))
    if side == 'orig':
        # exe builds the temp with the out-of-line CString_Construct
        m.add_stub(stub('CString_Construct', addrs['cstruct_orig'], 1, 4,
                        arg_masks=[0, 0], default={'ret': 0},
                        inline_ok=True))
    else:
        # ours calls the guard/lookup helpers; the exe inlined them all
        m.add_stub(stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 0, 0,
                        arg_masks=[0], default={'ret': inp['open']},
                        inline_ok=True))
        m.add_stub(stub('CNetwork::GetSessionHosting', addrs['gsh_ours'],
                        0, 0, arg_masks=[0], default={'ret': inp['host']},
                        inline_ok=True))
        m.add_stub(stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
                        0, 0, arg_masks=[0], default={'ret': game},
                        inline_ok=True))
        m.add_stub(stub('CInfGame::GetMultiplayerSettings',
                        addrs['getmps_ours'], 0, 0, arg_masks=[0],
                        default={'ret': mps_ret}, inline_ok=True))
        m.add_stub(stub('CNetwork::GetHostPlayerID', addrs['ghost_ours'],
                        0, 0, arg_masks=[0], default={'ret': inp['hostid']},
                        inline_ok=True))
        # compat CString("") temp ctor: exe uses CString_Construct instead
        m.add_stub(stub('CString::CString(LPCTSTR)', addrs['ctorlit_ours'],
                        1, 4, arg_masks=[0, 0], default={'ret': 0},
                        inline_ok=True))
    return m


W = dict(open=1, host=1, perm=1, hostnum=0, hostid=2, loc=2, dsize=4,
         val=0x2B)

SETS = {
    # hosting + permission granted: the ONLY check on this path -- plant a
    # location MISMATCH that must never be consulted (old ours consulted it)
    'host-ok': dict(W, loc=3),
    # flip: permission denied -> bail before the option set
    'host-denied': dict(W, perm=0),
    # client: permission stub returns 0 so a stray GetPermission call on
    # the client path would flip the verdict; location matches -> pass
    'client-loc-ok': dict(W, host=0, perm=0),
    # flip: location mismatch -> bail before the option set
    'client-loc-mismatch': dict(W, host=0, perm=0, loc=3),
    # session closed -> first guard -> bail, ret 0
    'closed': dict(W, open=0),
    # size must be SPEC+1 == 4: short and long both bail after the guard
    'size-short': dict(W, dsize=3),
    'size-long': dict(W, dsize=5),
    # client with no host player (-1): exe inline-resolves host id to 0,
    # GetHostPlayerID stub matches, location 0 != nMsgFrom 2 -> bail
    'client-no-host': dict(W, host=0, perm=0, hostnum=-1, hostid=0, loc=0),
}
