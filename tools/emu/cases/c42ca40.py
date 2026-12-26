"""0x42CA40 CBaldurMessage::OnSettingsCharacterSlotStatus(INT, BYTE*, DWORD)
-> BOOLEAN.

Client -> host "character slot status" handler; SIMPLER than the
OptionSet family (no SEH frame -- plain push esi, no fs:[0]; no
CString/SendFullSettingsToClients).  Ours matches the exe (CONFIRMED,
no fix).  Guard on session open AND hosting, both required:

    mov cl,[g_pChitin+0x1032]; je FALSE  (0x42CA45-0x42CA4E)
    mov cl,[g_pChitin+0x1033]; je FALSE  (0x42CA50-0x42CA58)

then dwSize == SPEC_MSG_HEADER_LENGTH + sizeof(SHORT) + sizeof(BYTE)
(== 6; [0x85E670]=3 read at 0x42CA5A, lea eax+3 cmp 0x42CA63-0x42CA68),
payload SHORT slot at pMessage[3] (0x42CA6E) sign-EXTENDED by
`movsx esi, dx` (0x42CA7C), BYTE status at pMessage[5] (0x42CA72).
Then the sender check: GetCharacterControlledByPlayer(slot) -- exe
inline-resolves the receiver [0x8CF6DC]->+0x1C54->+0x1BB2
(0x42CA76-0x42CA83), `call 0x5186C0` at 0x42CA90 -- must EQUAL nMsgFrom
(cmp 0x42CA95, jne FALSE 0x42CA99).  On match SignalCharacterStatus(
slot, status, FALSE, TRUE): `push 1; push 0; push edx; push esi`
0x42CAAA-0x42CAAF, `call 0x518BA0` at 0x42CAB6; TRUE epilogue 0x42CABB,
`ret 0xC` 0x42CABE / FALSE 0x42CAC1-0x42CAC4.

Stub map.  exe inlines the guard reads (planted chitin bytes at
+0x1032/+0x1033 drive them); ours calls out-of-line helpers -> absorbed
inline_ok stubs scripted from the same inp.  Compared stubs both sides:
GetCharacterControlledByPlayer (receiver masked; slot INT compared --
the movsx sign extension is the observable), SignalCharacterStatus
(receiver masked; slot, status, FALSE, TRUE all compared -- 4-arg
void stub).  exe-only absorbed: the inline receiver resolution
(planted g_pBaldurChitin + m_pObjectGame, orig side only).

Sets cover every arm; ctl defaults to nMsgFrom (2).  Control-flow flip:
GetCharacterControlledByPlayer ret 2 -> 3 (pass 2 compared calls vs
ctl-mismatch 1) and hosting guard 1 -> 0 (not-hosting 0 compared
calls); prove with --verbose record counts.  slot-neg feeds -2 as the
SHORT payload: both sides must sign-extend it to the same INT arg or
the compared call record diverges.

Expected verdicts: all seven sets EQUAL -- call records, u8 return and
the compared slot/status args match per side.
"""

CASE = {
    'name': 'CBaldurMessage_OnSettingsCharacterSlotStatus',
    'short': 'onsetslot',
    'exe': 0x42CA40,
    'ours': ('map', '?OnSettingsCharacterSlotStatus@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gccbp_orig': 0x5186C0,
        'gccbp_ours': ('map',
                       '?GetCharacterControlledByPlayer@CMultiplayerSettings@@QAEHH@Z'),
        'scs_orig': 0x518BA0,
        'scs_ours': ('map',
                     '?SignalCharacterStatus@CMultiplayerSettings@@QAEXHEEE@Z'),
        'spec_orig': 0x85E670,      # SPEC_MSG_HEADER_LENGTH (3), asserted
        'baldur_orig': 0x8CF6DC,    # g_pBaldurChitin (exe inlines its reads)
        # ours-side absorbed (the exe inlines these; ours calls them)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getmps_ours': ('map',
                        '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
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
    pdata = blk_alloc(8)         # SPEC 3 header zeroes + SHORT slot + BYTE
    chit = blk_alloc(0x2000)     # guards 0x1032/0x1033, cNetwork 0x952
    game = blk_alloc(0x40)       # CInfGame stand-in; mps = game+0x1BB2
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nmsg', b_nmsg, 4, 'val'), ('pmsg', b_pmsg, 4, 'val'),
                 ('dws', b_dws, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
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
        assert layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0] \
            == 0x1C54
        mps = layout.our_offsets(pdb, 'CInfGame')['m_multiplayerSettings'][0]
        assert mps == 0x1BB2

    # -- plants ------------------------------------------------------------
    m.set_arg('nmsg', 0, struct.pack('<I', 2))          # nMsgFrom, fixed
    m.set_arg('pmsg', 0, struct.pack('<I', pdata))
    m.set_arg('dws', 0, struct.pack('<I', inp['dsize']))
    m.uc.mem_write(pdata, bytes([0, 0, 0])
                   + struct.pack('<h', inp['slot'])
                   + bytes([inp['status'], 0, 0]))
    m.uc.mem_write(chit + 0x1032, bytes([inp['open']]))   # session open
    m.uc.mem_write(chit + 0x1033, bytes([inp['host']]))   # hosting
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        # exe resolves the receiver inline: [g_pBaldurChitin]->m_pObjectGame
        # (0x42CA76-0x42CA83 and 0x42CA9F-0x42CAA4); ours calls the absorbed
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

    m.add_stub(stub('CMultiplayerSettings::GetCharacterControlledByPlayer',
                    addrs['gccbp_' + side], 1, 4,
                    arg_masks=[0, None],       # receiver masked; slot compared
                    default={'ret': inp['ctl']}))
    m.add_stub(stub('CMultiplayerSettings::SignalCharacterStatus',
                    addrs['scs_' + side], 4, 16,
                    # receiver masked; slot, status, FALSE, TRUE compared
                    arg_masks=[0, None, None, None, None],
                    default={'ret': 0}))
    if side == 'ours':
        # ours calls the guard helpers; the exe inlined them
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
    return m


W = dict(open=1, host=1, ctl=2, slot=4, status=0x10, dsize=6)

SETS = {
    # open + hosting + controller match: SignalCharacterStatus fires, TRUE
    'pass': dict(W),
    # flip: controller != nMsgFrom -> bail before the signal (1 compared call)
    'ctl-mismatch': dict(W, ctl=3),
    # session closed -> first guard -> bail, ret 0
    'closed': dict(W, open=0),
    # flip: not hosting -> second guard -> bail, ret 0 (0 compared calls)
    'not-hosting': dict(W, host=0),
    # size must be SPEC+2+1 == 6: short and long both bail after the guards
    'size-5': dict(W, dsize=5),
    'size-7': dict(W, dsize=7),
    # negative SHORT slot: `movsx esi, dx` sign-extends (0x42CA7C); both
    # sides must push the same sign-extended INT arg to stay EQUAL
    'slot-neg': dict(W, slot=-2),
}
