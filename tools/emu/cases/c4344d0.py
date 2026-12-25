"""Case c4344d0: CBaldurMessage::CancelDialogRequestToServer (exe 0x4344D0).

BOOLEAN, thiscall, no stack args, ret 0xc... no: no args at all -- plain
thiscall with only `this`; returns BOOLEAN in al.  Ours: src/CMessage.cpp
6042.  Semantics: with the session open, a HOST whose
m_idHostPermittedDialog == cNetwork.m_idLocalPlayer resets the dialog
permit triplet in the CMultiplayerSettings (id, delay, b); a CLIENT
builds GetHostPlayerName()'s name into a temp CString, sends a 1-byte
payload (BYTE 1) to the host with SendSpecificMessage(sHostName,
SEND_GUARANTEED, MSG_TYPE_DIALOG, MSG_SUBTYPE_DIALOG_CANCEL_REQUEST(67),
pMessage, 1) and destroys the buffer.  Either way the four dialog-reply
members on `this` are cleared (m_bDialogRequestPending 0xd3,
m_bDialogReplyValue 0xd5, m_bDialogReplyReturned 0xd4,
m_nDialogReplyUpdates 0xd6) and TRUE comes back.  Closed session: FALSE
before anything else.

Fixture: g_pChitin / g_pBaldurChitin planted onto one CChitin /
CBaldurChitin pair of blocks (session open/hosting bytes 0x1032/0x1033,
m_idLocalPlayer 0x104c, the exe-only GetHostPlayerName lanes -- host id
0x10e0 and name table 0x1088 -- planted so the inline derefs are safe),
CInfGame block for the CMultiplayerSettings triplet at 0x1bb2+{0x9e,
0xa2, 0xa6}.  `this` block is 0xe0 so the four tail stores stay inside
it; the lanes are pre-planted nonzero so the resets are visible in
final_state.  The triplet lanes are pre-planted nonzero too, so the
host-match reset shows as three zeroing stores.

Absorbed asymmetries (inline_ok): GetHostPlayerName -- exe inlines it
into a -1 test on [chitin+0x10e0] plus two CString copy helpers
(0x7fcd07 operator=(CString const&) from the name-table entry -- the
bytes self-assign-check [this] vs [arg] -- and 0x7fcd57
operator=(char const*) assigning the "" literal 0x8c5cf8; both stubbed
exe-side only), ours calls the
out-of-line CNetwork method (stubbed ours-side, ret 0, CString& slot
masked).  CString dtor runs on every exe arm including the closed bail;
ours' ctor/dtor pair is partly elided -- dtor stub inline_ok both sides
(c434110 rule).  CreateBuffer/DestroyBuffer: exe inlines them with the
pool gate [0x8abe0c] >= 1 -> static 0x8d8fe4 (planted 0x12, so no
operator new/delete stubs); ours folds CreateBuffer to the static arm
for len <= 0x4000 and DestroyBuffer skips the static pointer
(src/CMessage.cpp:57 -- absorbed asymmetry, buffer identity through the
watched 1-byte STATICBUFFER lane, zero-planted both sides; the payload
byte 1 lands there on the client arm).  Ours-only inline_ok stubs ret
the planted lanes for the getters the exe inlines: GetSessionOpen /
GetSessionHosting ([chit+0x1032]/[+0x1033]), GetObjectGame
([gpb+0x1c54]), GetMultiplayerSettings (infg+our m_multiplayerSettings,
resolved via layout and asserted against the exe image fact 0x1bb2).
SendSpecificMessage (both sides, CNetwork method on [chitin+0x952])
masks the CString& slot (idx1) and pData (idx5, each side passes its
own STATICBUFFER); flags/type/subtype/dwSize lanes compare unmasked.

Constants asserted from real image bytes both sides: MSG_TYPE_DIALOG 68
[0x84CF51], MSG_SUBTYPE_DIALOG_CANCEL_REQUEST 67 [0x84CF54],
SEND_GUARANTEED 0x200 [0x85E664]; ours via map statics.

Sets: client arm with host id -1 (the "" literal operator= helper),
client arm with a name-table id (the operator=(CString const&) helper),
the FLIP pair's host
side -- hosting 0 -> 1 flips ours' GetSessionHosting stub ret AND the
planted [chit+0x1033] byte, so both sides leave the client arm (ssm
call 1 -> 0, --verbose proof) -- with the id match (triplet reset),
the id mismatch (reset skipped, lanes keep their planted values),
hosting == 2 (plain-truthiness host arm, exe `test`-style byte test)
still matching, and the closed-session bail.

Expected verdicts: reaching sets EQUAL(state) (CMultiplayerSettings /
STATICBUFFER / `this` lanes carry the per-set outcome), closed bail
EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::CancelDialogRequestToServer',
    'short': 'host id-match triplet reset vs client cancel-request send',
    'exe': 0x4344D0,
    'ours': ('map', '?CancelDialogRequestToServer@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xE0,           # tail stores reach 0xd6+4; must stay inside
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 1}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpb_orig': 0x8CF6DC,
        'gpb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ssm_orig': 0x7A84F0,   # exe CNetwork::SendSpecificMessage
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'ghp_ours': ('map', '?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z'),
        'dtor_orig': 0x7FCC1A,      # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'cctor_orig': 0x7FCD07,     # exe CString operator=(CString const&)
        'cstr_orig': 0x7FCD57,      # exe CString operator=(char const*)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gms_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'pool_orig': 0x8ABE0C,      # CreateBuffer pool free count
        'ty_orig': 0x84CF51,        # MSG_TYPE_DIALOG
        'ty_ours': ('map', '?MSG_TYPE_DIALOG@CBaldurMessage@@2EB'),
        'st_orig': 0x84CF54,        # MSG_SUBTYPE_DIALOG_CANCEL_REQUEST
        'st_ours': ('map',
                    '?MSG_SUBTYPE_DIALOG_CANCEL_REQUEST@CBaldurMessage@@2EB'),
        'sga_orig': 0x85E664,       # SEND_GUARANTEED
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chit = blk_alloc(0x1100)   # +0x1032/0x1033 session, 0x104c idlocal,
    #                           0x1088 name table, 0x10e0 inline host id
    gpb = blk_alloc(0x1C58)    # +0x1c54 m_pObjectGame (host branch deref)
    infg = blk_alloc(0x1C60)   # CMultiplayerSettings at +0x1bb2
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    gs_off = mps_off = 0
    if side == 'ours':
        import layout
        o = layout.our_offsets(pdb, 'CChitin')
        assert o['cNetwork'][0] == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        # exe reads [chit+0x104c]; ours reads cNetwork.m_idLocalPlayer --
        # the same planted lane only if these line up
        assert net['m_idLocalPlayer'][0] == 0x6FA
        b = layout.our_offsets(pdb, 'CBaldurMessage')
        assert b['m_bDialogRequestPending'][0] == 0xD3
        assert b['m_bDialogReplyReturned'][0] == 0xD4
        assert b['m_bDialogReplyValue'][0] == 0xD5
        assert b['m_nDialogReplyUpdates'][0] == 0xD6
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == 0x1C54   # exe host-branch chain
        ig = layout.our_offsets(pdb, 'CInfGame')
        assert ig['m_multiplayerSettings'][0] == 0x1BB2
        ms = layout.our_offsets(pdb, 'CMultiplayerSettings')
        assert ms['m_idHostPermittedDialog'][0] == 0x9E
        assert ms['m_nHostPermittedDialogDelay'][0] == 0xA2
        assert ms['m_bHostPermittedDialog'][0] == 0xA6
        mps_off = ig['m_multiplayerSettings'][0]

    # -- image constants (asserted, never planted) ------------------------
    for k, want in (('ty', 68), ('st', 67)):
        got = m.uc.mem_read(a(k), 1)[0]
        assert got == want, f'{k}: {got:#x} != {want:#x}'
    got = struct.unpack('<I', m.uc.mem_read(a('sga'), 4))[0]
    assert got == 0x200, f'sga: {got:#x} != 0x200'

    # -- plants (identical on both sides; ours reaches most of these
    #    through the out-of-line-getter stubs instead, so the exe-offset
    #    bytes it never loads are inert on that side) ---------------------
    m.uc.mem_write(a('chitin'), pack('<I', chit))
    m.uc.mem_write(a('gpb'), pack('<I', gpb))
    m.uc.mem_write(chit + 0x1032, pack('<B', inp['open']))
    m.uc.mem_write(chit + 0x1033, pack('<B', inp['hosting']))
    m.uc.mem_write(chit + 0x104C, pack('<I', inp['idlocal']))
    m.uc.mem_write(chit + 0x10E0, pack('<I', inp['idhost'] & 0xFFFFFFFF))
    m.uc.mem_write(chit + 0x1088 + 4, pack('<I', 0x51515151))
    m.uc.mem_write(gpb + 0x1C54, pack('<I', infg))
    m.uc.mem_write(infg + 0x1BB2 + 0x9E, pack('<I', inp['mhostid']))
    m.uc.mem_write(infg + 0x1BB2 + 0xA2, pack('<I', 0xA5A5A5A5))
    m.uc.mem_write(infg + 0x1BB2 + 0xA6, pack('<B', 1))
    # `this` tail lanes pre-planted so the four resets are visible
    m.set_this(0xD3, b'\x01')
    m.set_this(0xD4, b'\x01')
    m.set_this(0xD5, b'\x01')
    m.set_this(0xD6, pack('<I', 7))
    if side == 'orig':
        # pool >= the 1-byte request -> exe static arm (no new/delete)
        m.uc.mem_write(addrs['pool_orig'], pack('<I', 0x12))
        m.uc.mem_write(0x8D8FE4, b'\x00')
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00')

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # idx1 = CString& slot, idx5 = pData (per-side
                # STATICBUFFER; identity proven by the wxbuf lane)
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    # inline_ok both sides: the exe dtors the shared-empty temp on every
    # arm including the closed bail; ours' ctor/dtor pair is elided from
    # some arms by the optimizer.  Empty-string dtor: no effect either way.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe inlines GetHostPlayerName as a -1 test plus two CString
        # copy helpers into the sHostName temp; both absorbed (ours has
        # no matching calls -- it runs the out-of-line method instead).
        m.add_stub({'name': 'CString::operator=(CString const&)', 'kind': 'code',
                    'addr': addrs['cctor_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                    'addr': addrs['cstr_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours calls GetHostPlayerName out of line; the exe never does
        # (inlined helpers above).  CString& out-slot masked (per-side
        # stack temp; content never compared -- ssm masks idx1 too).
        m.add_stub({'name': 'CNetwork::GetHostPlayerName', 'kind': 'code',
                    'addr': addrs['ghp_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # exe inlines these four getters (byte loads / lane derefs); the
        # stubs ret the pre-planted lanes so ours' out-of-line calls
        # land on the same state.
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['hosting']},
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': infg},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetMultiplayerSettings',
                    'kind': 'code', 'addr': addrs['gms_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': infg + mps_off}, 'inline_ok': True})
    return m


SETS = {
    # client arm, host id -1: exe builds the temp from the "" literal
    # (0x7fcd57 helper), sends the 1-byte payload, clears the tail
    'client-literal': dict(open=1, hosting=0, idhost=0xFFFFFFFF,
                           idlocal=7, mhostid=7),
    # client arm with a name-table id: exe takes operator=(CString const&)
    # (0x7fcd07) instead; same send + tail shape
    'client-named': dict(open=1, hosting=0, idhost=1, idlocal=7, mhostid=7),
    # FLIP (vs client-literal): hosting 0 -> 1 flips ours'
    # GetSessionHosting stub ret AND the planted [chit+0x1033] byte, so
    # both sides leave the client arm; ids match -> the three
    # CMultiplayerSettings reset stores land (id 7 -> 0, delay -> 0,
    # byte -> 0), no send
    'host-match': dict(open=1, hosting=1, idhost=1, idlocal=7, mhostid=7),
    # ids differ: host arm entered but the triplet reset is skipped --
    # the three lanes keep their planted values through the run
    'host-mismatch': dict(open=1, hosting=1, idhost=1, idlocal=8,
                          mhostid=7),
    # hosting == 2: plain-truthiness test on both sides still enters the
    # host arm; match -> reset (mirrors the row-11 hosting-2 proof)
    'host-2': dict(open=1, hosting=2, idhost=1, idlocal=7, mhostid=7),
    # closed session: FALSE before anything else, dtor only
    'closed': dict(open=0, hosting=0, idhost=1, idlocal=7, mhostid=7),
}
