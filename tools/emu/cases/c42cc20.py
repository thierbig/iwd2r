"""0x42CC20 CBaldurMessage::OnSettingsArbitrationLockRequest(INT, BYTE*,
DWORD) -> BOOLEAN.

Client -> host "arbitration lock request" handler; SIMPLER than the
OptionSet family (no SEH frame, no CString/SendFullSettingsToClients).
Ours matches the exe (CONFIRMED, no fix).  Guard on session open AND
hosting, both required:

    mov cl,[g_pChitin+0x1032]; je FALSE  (0x42CC25-0x42CC2D)
    mov cl,[g_pChitin+0x1033]; je FALSE  (0x42CC2F-0x42CC37)

NO size guard: the payload byte is read straight off the SPEC constant
(`mov ecx,[0x85E670]` 0x42CC3D, `mov dl,[ecx+eax]` 0x42CC43 = pMessage[3]
-> bLockValue; VC6 parks it in the dead pMessage home slot
`mov [esp+8],dl` 0x42CC59, reloads 0x42CC78).  Then the permission gate:

    LEADER = [0x84C539] (=6, xor ecx/mov cl 0x42CC51-0x42CC53)
    GetPermission(nMsgFrom, LEADER) `call 0x517FE0` 0x42CC69
    cmp al,1; jne 0x42CC90  -- DENIED SKIPS the state write but STILL
    returns TRUE (mov al,1 0x42CC90 after the skip)

On grant: SetArbitrationLockStatus(bLockValue, 0) -- receiver inline-
resolved [0x8CF6DC]->+0x1C54->+0x1BB2 (0x42CC46-0x42CC4B, 0x42CC72-
0x42CC7C), `push 0; push eax` 0x42CC82-0x42CC84, `call 0x519120` at
0x42CC8B.  TRUE epilogue `ret 0xC` 0x42CC92; FALSE 0x42CC95-0x42CC97.

Stub map.  exe inlines the guard reads (planted chitin bytes at
+0x1032/+0x1033 drive them); ours calls out-of-line helpers -> absorbed
inline_ok stubs scripted from the same inp.  Compared stubs both sides:
GetPermission (receiver masked; nMsgFrom + LEADER 6 compared -- ours
constant asserted == exe byte 0x84C539; ret compared: the deny flip),
SetArbitrationLockStatus (the state observable; receiver masked,
bLockValue + the literal 0 second arg compared).  exe-only absorbed:
the inline receiver resolution (planted g_pBaldurChitin + m_pObjectGame,
orig side only).

Sets cover every arm; perm defaults to 1.  Control-flow flip:
GetPermission ret 1 -> 0 (pass 2 compared calls vs perm-deny 1 -- the
call still returns TRUE); hosting guard 1 -> 0 (not-hosting 0 compared
calls); prove with --verbose record counts.

Expected verdicts: all five sets EQUAL -- call records, u8 return and
the compared bLockValue byte match per side.
"""

CASE = {
    'name': 'CBaldurMessage_OnSettingsArbitrationLockRequest',
    'short': 'onsetarbreq',
    'exe': 0x42CC20,
    'ours': ('map', '?OnSettingsArbitrationLockRequest@CBaldurMessage@@QAEEHPAEI@Z'),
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
        'setarb_orig': 0x519120,
        'setarb_ours': ('map', '?SetArbitrationLockStatus'
                              '@CMultiplayerSettings@@QAEXEE@Z'),
        'leader_orig': 0x84C539,    # CGamePermission::LEADER (6), asserted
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
    pdata = blk_alloc(8)         # SPEC 3 header zeroes + payload byte
    chit = blk_alloc(0x2000)     # guards 0x1032/0x1033, cNetwork 0x952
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
        assert layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0] \
            == 0x1C54
        mps = layout.our_offsets(pdb, 'CInfGame')['m_multiplayerSettings'][0]
        assert mps == 0x1BB2

    # -- plants ------------------------------------------------------------
    m.set_arg('nmsg', 0, struct.pack('<I', 2))          # nMsgFrom, fixed
    m.set_arg('pmsg', 0, struct.pack('<I', pdata))
    m.set_arg('dws', 0, struct.pack('<I', 4))   # dwSize never read either side
    m.uc.mem_write(pdata, bytes([0, 0, 0, inp['val'], 0, 0, 0, 0]))
    m.uc.mem_write(chit + 0x1032, bytes([inp['open']]))   # session open
    m.uc.mem_write(chit + 0x1033, bytes([inp['host']]))   # hosting
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        # exe resolves the receiver inline: [g_pBaldurChitin]->m_pObjectGame
        # (0x42CC46-0x42CC4B and 0x42CC72-0x42CC7C); ours calls the absorbed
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
    m.add_stub(stub('CMultiplayerSettings::SetArbitrationLockStatus',
                    addrs['setarb_' + side], 2, 8,
                    # receiver masked; bLockValue + literal 0 compared
                    arg_masks=[0, None, None],
                    default={'ret': 0}))
    if side == 'ours':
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
    return m


W = dict(open=1, host=1, perm=1, val=0x2B)

SETS = {
    # hosting + permission granted: SetArbitrationLockStatus fires, TRUE
    'pass': dict(W),
    # flip: permission denied -> the state write is SKIPPED but the call
    # still returns TRUE (exe jne 0x42CC90 -> mov al,1)
    'perm-deny': dict(W, perm=0),
    # payload byte 0 through the granted path
    'val-zero': dict(W, val=0),
    # session closed -> first guard -> bail, ret 0
    'closed': dict(W, open=0),
    # flip: not hosting -> second guard -> bail, ret 0 (0 compared calls)
    'not-hosting': dict(W, host=0),
}
