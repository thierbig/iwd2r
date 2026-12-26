"""0x42CAD0 CBaldurMessage::SendArbitrationLockRequestToServer(BOOLEAN) ->
BOOLEAN.

The MP client -> host "send my arbitration-lock request" message builder.
Both sides run the same flow:  guard on session open AND not hosting,
fetch the host player's name, bail if it is empty, build a ONE byte
payload (bLockValue), CNetwork::SendSpecificMessage(sHostName,
SEND_GUARANTEED, MSG_TYPE_MPSETTINGS 77,
MSG_SUBTYPE_MPSETTINGS_LOCK_REQUEST 76, buf, 1), free the buffer,
return TRUE.

The exe inlines everything around SSM (listing 0x42caf5-0x42cbcc):

    session open   byte [chitin+0x1032]                (0x42caf5)
    hosting==1     byte [chitin+0x1033]                (0x42cb0b)
    host id        [chitin+0x10E0], -1 -> name ""      (0x42cb1a)
    name fetch     [chitin+0x1088+id*4] -> CString
                   operator= 0x7FCD07 / from "" 0x7FCD57 (0x42cb41/0x42cb2e)
    name==""       strcmp 0x7E7A54 against 0x8C5CF8    (0x42cb50)
    buffer         pool [0x8ABE0C]>=1 -> static 0x8D8FE4,
                   else operator_new 0x7FC95B          (0x42cb60)
    payload        buf[0] = (BOOLEAN) arg0             (0x42cb80/0x42cb84)
    send           SSM 0x7A84F0, receiver [g_pChitin]+0x952, dwSize push 1
    free           buf==0x8D8FE4 ? skip : operator_delete 0x7FC984
                   (0x42cbc0)

Ours CALLS the helpers instead (CNetwork.cpp out-of-line):
GetSessionOpen / GetSessionHosting / GetHostPlayerName are ours-only calls
(stubbed, inline_ok), and `sHostName == ""` compiles to the compat free
function CStringCompare (out-of-line in mfc_string.cpp; ours-only,
inline_ok, per-set ret mirroring the exe strcmp).  Ours' CreateBuffer /
DestroyBuffer are `static inline` CMessage.cpp helpers that fold for
dwSize=1 -> STATICBUFFER with no new/delete and no NULL check, so the
exe's operator_new/operator_delete arms are unreachable ours-side (same
conclusion as c431ca0: dwSize is a fixed 1, never > 0x4000).  The pool
count [0x8ABE0C] is planted 2 in every set so the exe takes the static
buffer too and both sides write the same watched bytes; new/delete never
fire (stubbed inline_ok anyway).

Compared stubs both sides: SSM (receiver pinned = the SAME planted chitin
blob -- ours' cNetwork embed offset asserted 0x952 from the live PDB;
name temp ptr and buffer pointer masked per-side; SEND_GUARANTEED, type
77, subtype 76 and dwSize 1 pinned) and the sHostName ~CString (temp on
each side's frame -> arg-masked).

Image watch 'wxbuf' (4 bytes): exe 0x8D8FE4 vs ours
?STATICBUFFER@@3PAEA (map-resolved CMessage.cpp file-static, c431ca0
idiom), both zero-planted in build() -- only buf[0] is written (the
payload byte) and the bail sets must leave the window zero.

Sets cover every arm:  pass (host id 0 and 1 -> both exe operator= sites
exercised across the ok sets), blank host name (strcmp equal -> bail),
no host (id -1 -> operator= from the "" literal -> bail), session closed,
session hosting.  The control-flow flip is carried by the absorbed
guard/name stubs:  'ok'/'ok-id1' reach SSM, every other set bails before
it with return 0 (prove with --verbose record counts: 2 records = SSM +
dtor vs 1 record = dtor alone).

Expected verdicts:  all six sets EQUAL -- call records and u8 return
match per side, and the image lane compares the single payload byte.
"""

CASE = {
    'name': 'CBaldurMessage_SendArbitrationLockRequestToServer',
    'short': 'sendlockreq',
    'exe': 0x42CAD0,
    'ours': ('map', '?SendArbitrationLockRequestToServer@CBaldurMessage@@QAEEE@Z'),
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
        'opeq_lit_orig': 0x7FCD57,  # CString::operator=(char const*) from ""
        'opeq_ptr_orig': 0x7FCD07,  # CString::operator= from the name array
        'strcmp_orig': 0x7E7A54,    # sHostName == ""
        'new_orig': 0x7FC95B,       # dead: pool planted >= 1
        'delete_orig': 0x7FC984,    # dead: buffer == static
        # ours-side absorbed (the exe inlines all of these)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'ghpn_ours': ('map', '?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z'),
        'scmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # image constants: asserted live, never planted
        'ty_orig': 0x84CF7A,        # MSG_TYPE_MPSETTINGS (77)
        'st_orig': 0x84CF86,        # MSG_SUBTYPE_MPSETTINGS_LOCK_REQUEST (76)
        'sga_orig': 0x85E664,       # SEND_GUARANTEED (0x200)
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'pool_orig': 0x8ABE0C,      # CreateBuffer pool free count
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    name_bytes = inp['name'].encode('ascii')
    assert len(name_bytes) <= 12
    empty = inp['hid'] < 0 or inp['name'] == ''

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    b_lock = blk_alloc(4)
    strb = blk_alloc(0x20)       # fake CStringData + name chars
    chit = blk_alloc(0x2000)     # spans guards 0x1032/0x1033, id 0x10E0,
                                 # name array 0x1088, cNetwork embed 0x952
    data_ptr = strb + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('lock', b_lock, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x4d'   # type 77
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x4c'   # subtype 76
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<i', 0x200)   # SEND_GUARANTEED
    else:
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<i', 0x200)
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952

    # -- plants ------------------------------------------------------------
    m.set_arg('lock', 0, struct.pack('<I', inp['lock']))
    m.uc.mem_write(chit + 0x1032, bytes([inp['open']]))   # session open
    m.uc.mem_write(chit + 0x1033, bytes([inp['host']]))   # hosting
    m.uc.mem_write(chit + 0x10E0, struct.pack('<i', inp['hid']))
    if inp['hid'] >= 0:   # player-name pointer array entry
        m.uc.mem_write(chit + 0x1088 + 4 * inp['hid'],
                       struct.pack('<I', data_ptr))
    m.uc.mem_write(data_ptr - 8, struct.pack('<i', len(name_bytes)))
    m.uc.mem_write(data_ptr, name_bytes)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        m.uc.mem_write(addrs['pool_orig'], struct.pack('<I', 2))
        m.uc.mem_write(0x8D8FE4, b'\x00' * 4)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 4)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952 pinned, SEND_GUARANTEED / type 77 /
                # subtype 76 / dwSize 1 pinned; name temp + buffer masked
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'orig':
        # the exe's fully inlined name/guard/buffer machinery: absorbed
        # one-sided shapes ours does not have
        m.add_stub({'name': 'CString::operator=(lit)', 'kind': 'code',
                    'addr': addrs['opeq_lit_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::operator=(ptr)', 'kind': 'code',
                    'addr': addrs['opeq_ptr_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # drives the exe's empty-name bail (ours: CStringCompare stub)
        m.add_stub({'name': 'strcmp', 'kind': 'code',
                    'addr': addrs['strcmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0,
                    'default': {'ret': 0 if empty else 1},
                    'inline_ok': True})
        m.add_stub({'name': 'operator_new', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'operator_delete', 'kind': 'code',
                    'addr': addrs['delete_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        # ours calls the guard/name helpers; the exe inlined them all
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': inp['open']}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': inp['host']}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetHostPlayerName', 'kind': 'code',
                    'addr': addrs['ghpn_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4,
                    # out CString& on ours' frame <- fake CStringData ptr
                    'writes': [(1, [data_ptr])], 'default': {'ret': 0},
                    'inline_ok': True})
        # compat `sHostName == ""`: per-set ret mirroring the exe strcmp
        m.add_stub({'name': 'CStringCompare', 'kind': 'code',
                    'addr': addrs['scmp_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0,
                    'default': {'ret': 0 if empty else 1},
                    'inline_ok': True})
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, host=0, hid=0, name='Hero', lock=0x2B)

SETS = {
    # pass: host id 0, name from the player array, payload byte 0x2B
    'ok': dict(W),
    # pass via array slot 1, max payload byte
    'ok-id1': dict(W, hid=1, name='NPC', lock=0xFF),
    # host exists but the name is blank -> strcmp equal -> bail, ret 0
    'blank-name': dict(W, name=''),
    # no host player (id -1) -> name from the "" literal -> bail, ret 0
    'no-host': dict(W, hid=-1),
    # session closed -> first guard -> bail, ret 0
    'closed': dict(W, open=0),
    # hosting == TRUE -> second guard -> bail, ret 0
    'hosting': dict(W, host=1),
}
