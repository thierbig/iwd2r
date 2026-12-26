"""0x42CCA0 CBaldurMessage::SendArbitrationLockStatus(BOOLEAN, BYTE) ->
BOOLEAN.

The host -> all-clients arbitration-lock status broadcast.  Shape B of
the MPSETTINGS family (no host-name path):  guard on session open AND
hosting, build a TWO byte payload (bStatus, a2), construct a temporary
CString("") for the recipient name, CNetwork::SendSpecificMessage(tmp,
SEND_ALL_PLAYERS | SEND_GUARANTEED (0x300), MSG_TYPE_MPSETTINGS 77,
MSG_SUBTYPE_MPSETTINGS_LOCK_STATUS 108, buf, 2), free the buffer,
return TRUE.

The exe inlines everything around SSM (listing 0x42ccba-0x42cd60):

    session open   byte [chitin+0x1032], test cl,cl    (0x42ccba)
    hosting        byte [chitin+0x1033], test cl,cl    (0x42ccc9)
    buffer         pool [0x8ABE0C]>=2 -> static 0x8D8FE4,
                   else operator_new(2) 0x7FC95B       (0x42ccd7)
    payload        buf[0] = arg0, buf[1] = arg1        (0x42ccfb..0x42cd05)
    temp name      CString_Construct from "" 0x8C5CF8  (0x42cd11, 0x7FCC88)
    send           flags [0x85E664] | [0x85E660] = 0x300 (0x42CD16/0x42CD3C)
                   subtype [0x84CF84] = 0x6C (108)     (0x42cd1e)
                   type [0x84CF7A] = 0x4D (77)         (0x42cd26)
                   SSM 0x7A84F0, dwSize push 2, receiver [g_pChitin]+0x952
    cleanup        ~CString 0x7FCC1A on the temp (0x42cd60), operator_delete
                   0x7FC984 only when buf != 0x8D8FE4  (0x42cd6e)
    return         TRUE 0x42cd76 / bail FALSE 0x42cd8e, ret 8 (2 dwords of
                   pushed BOOLEAN params)

Ours CALLS the guards (CNetwork.cpp out-of-line GetSessionOpen /
GetSessionHosting -> ours-only stubs) and constructs the temp with the
compat CString(LPCTSTR) ctor ??0CString@@QAE@PBD@Z (mfc_string.cpp,
ours-only stub, absorbed); the exe builds the temp via the out-of-line
CString_Construct helper instead (exe-only stub, absorbed).  Ours'
CreateBuffer/DestroyBuffer are `static inline` CMessage.cpp helpers that
fold for dwSize=2 -> STATICBUFFER with no new/delete and no NULL check,
so the exe's operator_new/operator_delete arms are unreachable ours-side
(stubbed inline_ok anyway).  The pool count [0x8ABE0C] is planted 3 in
every set so the exe takes the static buffer too and both sides write
the same watched bytes.

Compared stubs both sides: SSM (receiver pinned = the SAME planted
chitin blob -- ours' cNetwork embed offset asserted 0x952 from the live
PDB; temp-CString and buffer pointers masked per-side; the send flags
arg is NOT masked so both sides' SEND_ALL_PLAYERS|SEND_GUARANTEED data
reads are compared byte-for-byte, likewise type 77 / subtype 108 /
dwSize 2) and the ~CString on the temp (per-side frame -> arg-masked).

Image watch 'wxbuf' (4 bytes): exe 0x8D8FE4 vs ours
?STATICBUFFER@@3PAEA (map-resolved CMessage.cpp file-static, c431ca0
idiom), both zero-planted in build() -- buf[0..1] carry the payload and
the bail sets must leave the window zero.

Sets cover every arm:  pass (open+hosting, two payload variants proving
both bytes), session closed (guard 1), not hosting (guard 2).  The
exe's hosting test is `test cl,cl` here (any nonzero passes) vs shape
A's `cmp 1`; planted host values are 0/1 so both spellings agree.  The
control-flow flip is carried by the absorbed guard stubs:  'ok' sets
reach SSM, the bail sets stop before it with return 0 (prove with
--verbose record counts: 2 records = SSM + dtor vs 1 record = dtor
alone).

Expected verdicts:  all four sets EQUAL -- call records and u8 return
match per side, and the image lane compares the full 2-byte payload.
"""

CASE = {
    'name': 'CBaldurMessage_SendArbitrationLockStatus',
    'short': 'sendlockstat',
    'exe': 0x42CCA0,
    'ours': ('map', '?SendArbitrationLockStatus@CBaldurMessage@@QAEEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 4}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # exe-side absorbed compiler shapes (ours calls helpers instead)
        'cstruct_orig': 0x7FCC88,   # CString_Construct from "" literal
        'new_orig': 0x7FC95B,       # dead: pool planted >= 2
        'delete_orig': 0x7FC984,    # dead: buffer == static
        # ours-side absorbed (the exe inlines these; ours calls them)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'ctorlit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # image constants: asserted live, never planted
        'ty_orig': 0x84CF7A,        # MSG_TYPE_MPSETTINGS (77)
        'st_orig': 0x84CF84,        # MSG_SUBTYPE_MPSETTINGS_LOCK_STATUS (108)
        'sga_orig': 0x85E664,       # SEND_GUARANTEED (0x200)
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'sgp_orig': 0x85E660,       # SEND_ALL_PLAYERS (0x100)
        'sgp_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'pool_orig': 0x8ABE0C,      # CreateBuffer pool free count
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    b_stat = blk_alloc(4)
    b_a2 = blk_alloc(4)
    chit = blk_alloc(0x2000)     # spans guards 0x1032/0x1033 and the
                                 # cNetwork embed at 0x952
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('stat', b_stat, 4, 'val'), ('a2', b_a2, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x4d'   # type 77
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x6c'   # subtype 108
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<i', 0x200)   # SEND_GUARANTEED
        assert m.uc.mem_read(addrs['sgp_orig'], 4) == \
            struct.pack('<i', 0x100)   # SEND_ALL_PLAYERS
    else:
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<i', 0x200)
        assert m.uc.mem_read(addrs['sgp_ours'], 4) == \
            struct.pack('<i', 0x100)
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952

    # -- plants ------------------------------------------------------------
    m.set_arg('stat', 0, struct.pack('<I', inp['stat']))
    m.set_arg('a2', 0, struct.pack('<I', inp['a2']))
    m.uc.mem_write(chit + 0x1032, bytes([inp['open']]))   # session open
    m.uc.mem_write(chit + 0x1033, bytes([inp['host']]))   # hosting
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        m.uc.mem_write(addrs['pool_orig'], struct.pack('<I', 3))
        m.uc.mem_write(0x8D8FE4, b'\x00' * 4)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 4)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952 pinned; temp-CString + buffer
                # pointers masked; flags/type/subtype/dwSize compared
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'orig':
        # the exe's out-of-line ctor/delete helpers: absorbed one-sided
        # shapes ours spells differently (compat CString(LPCTSTR) ctor)
        m.add_stub({'name': 'CString_Construct', 'kind': 'code',
                    'addr': addrs['cstruct_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'operator_new', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'operator_delete', 'kind': 'code',
                    'addr': addrs['delete_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        # ours calls the guard helpers; the exe inlined them both
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': inp['open']}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': inp['host']}, 'inline_ok': True})
        # compat CString("") temp ctor: exe uses CString_Construct instead
        m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['ctorlit_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, host=1, stat=1, a2=0x2B)

SETS = {
    # pass: both guards true, payload (1, 0x2B)
    'ok': dict(W),
    # pass with max payload bytes proving both buf writes
    'ok-max': dict(W, stat=0xFF, a2=0xFF),
    # session closed -> first guard -> bail, ret 0
    'closed': dict(W, open=0),
    # not hosting -> second guard -> bail, ret 0
    'not-hosting': dict(W, host=0),
}
