"""0x43B080 CBaldurMessage::OnDeleteAreaPoll(nMsgFrom, pByteMessage, dwSize)
-- the host's DELETEAREA poll handler (exe 0x43B080, ret 0xc; ours
CMessage.cpp:8813, evidence docs/evidence/43B080.md).  Only a connected
client answers; the client votes yes iff the polled area exists, holds no
creatures and is not the game's master area, and a yes clears the
existing undelete marker byte.

Shape, verified instruction-by-instruction against the exe listing
(/tmp/task97-nsb9h/exe-43b080.txt): this saved in esi; guards
[g_pChitin]+0x1032 != 0 (session open) else FALSE and [chitin]+0x1033
!= 1 (not hosting) else FALSE (shared bail tail 0x43b182 xor al,al /
ret 0xc); then areaLen = pMsg[SPEC_MSG_HEADER_LENGTH] (header length
from the global [0x85e670], image value 3), CString(pMsg+4, areaLen)
via 0x7fa7f5, and TWO by-value copies via 0x7fc98f (GetArea's temp
0x43b0f7, SendDeleteAreaVote's temp 0x43b150); GetObjectGame 0x40cb10
runs NATIVE both sides (reads only [g_pBaldurChitin+0x1c54]; c430dc0
waiver-2 precedent); GetArea 0x5b7510 stubbed inline_ok -- the recorded
ret is a per-side image pointer (c46e130 copy_ptr precedent) and the
call is proven indirectly because the yes arm's marker write derefs its
return.  Vote: miss 0x43b13b / m_nCharacters ([area+0x1ed]) != 0
0x43b118 / master ([game+0x3812]) 0x43b12c all vote no; else
`mov byte [eax+0xae6], bl` (0x43b12e, CLEARS the marker) and vote 1.
SendDeleteAreaVote 0x43b1a0 is a RECORDED stub -- the vote observable:
receiver compared, the sArea stack temp masked (per-side address) and
bVote masked 0xFF (machine.py _rec_args' documented case: the exe's
vote-flag slot still holds the pushed-this value in its upper bytes;
ours' codegen movzx's).  dtor 0x7fcc1a; return TRUE.

Layout drift, all read live (never literal on our side): the marker
byte is exe 0xAE6 / ours 0xAF8 (+0x12; the CGameArea embeds shrank in
the CInfinity/CVisibilityMap packs, moving ours' tail closer but CGameArea
itself was never packed) -- anchored like c43b680, exe's
area blob is its real CGameContainer::STATICBUFFER at 0x8D8FE4 and
ours' blob is ?STATICBUFFER@CGameContainer@@2PAEA (0xECDC08) minus
ours' live field_AE6, so ours' drifted clear lands exactly ON the named
symbol, which the image watch compares byte-vs-byte.  m_nCharacters
happens to sit at the same offset both sides (ours' PDB says 493 ==
0x1ED; still planted per side).  m_pGameAreaMaster now matches the exe
(0x3812 both sides after the CInfGame-adjacent packs; still read live
and planted at that offset in the game blob).  The marker byte is planted 1
so the yes-vote clear to 0 is observable on the watch (no-vote sets
leave it 1 on both sides).  CString construct/copy/dtor are inline_ok
stubs both sides (c430dc0 waiver-7 precedent); vote-yes ceilings at
EQUAL(state) -- per-side image write addresses keep the write
sequences different, the watch proves the byte; the other five sets
write no image bytes and go full EQUAL.
"""

import struct
from pathlib import Path

EXE_SPEC_MSG = 0x85E670          # CNetwork::SPEC_MSG_HEADER_LENGTH (== 3)
EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_GETAREA = 0x5B7510           # CInfGame::GetArea(CString)
EXE_SDV = 0x43B1A0               # CBaldurMessage::SendDeleteAreaVote
EXE_CTOR_LEN = 0x7FA7F5          # CString::CString(const char*, int)
EXE_CTOR_COPY = 0x7FC98F         # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A              # CString::~CString
EXE_STATIC_BUF = 0x8D8FE4        # exe CGameContainer::STATICBUFFER (0x4000)
EXE_AREA_FIELD = 0xAE6           # exe CGameArea undelete marker byte
EXE_NCHARS = 0x1ED               # exe CGameArea::m_nCharacters
EXE_MASTER = 0x3812              # exe CInfGame::m_pGameAreaMaster
MSG_LEN_OFF = 3                  # SPEC_MSG_HEADER_LENGTH
MSG_LEN = 6                      # "AR1000"
MSG_BYTES = MSG_LEN_OFF + 1 + MSG_LEN               # 10: ..[3]=6 [4..9]
                                                    # (no bDelete tail --
                                                    # the poll reads only
                                                    # the header + area)

CASE = {
    'name': 'CBaldurMessage::OnDeleteAreaPoll',
    'short': 'host DELETEAREA poll: session/host guards, length-prefixed '
             'area resref out of the message, GetArea, yes iff the area '
             'exists / is empty / is not the master area (clears the '
             'undelete marker), then SendDeleteAreaVote',
    'exe': 0x43B080,
    'ours': ('map', '?OnDeleteAreaPoll@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: exe returns mov al,1 / xor al,al
    'image': [{'name': 'areabuf',
               'orig': EXE_STATIC_BUF + EXE_AREA_FIELD,
               'ours': ('map', '?STATICBUFFER@CGameContainer@@2PAEA'),
               'size': 1}],
    'extra': {
        'spec_orig': EXE_SPEC_MSG,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ga_orig': EXE_GETAREA,
        'ga_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
        'sdv_orig': EXE_SDV,
        'sdv_ours': ('map', '?SendDeleteAreaVote@CBaldurMessage@@'
                     'QAEEVCString@@E@Z'),
        'ctwl_orig': EXE_CTOR_LEN,
        'ctwl_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ctc_orig': EXE_CTOR_COPY,
        'ctc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctd_orig': EXE_DTOR,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # the area blob anchor: exe's real STATICBUFFER (its clear lands
        # at +0xAE6 inside it); ours' STATICBUFFER minus ours' live
        # field_AE6 so the drifted clear lands ON the symbol
        'abuf_orig': EXE_STATIC_BUF,
        'abuf_ours': ('map', '?STATICBUFFER@CGameContainer@@2PAEA'),
    },
}

W = dict(session=1, host=0, hit=1, nchars=0, master=0)
SETS = {
    'vote-yes': dict(W),                 # empty, non-master -> vote 1 +
                                         # marker clear (EQUAL(state) +
                                         # image watch)
    'vote-no-nonempty': dict(W, nchars=1),   # m_nCharacters != 0
    'vote-no-master': dict(W, master=1),     # area IS the master area
    'area-miss': dict(W, hit=0),             # GetArea -> NULL, still votes
    'session-closed': dict(W, session=0),    # first guard -> FALSE
    'is-host': dict(W, host=1),              # second guard -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1032/0x1033, game 0x1C54
    game = blk_alloc(0x4000)     # spans the master pointer 0x3812 both sides
    msg = blk_alloc(MSG_BYTES)
    b_nmsg = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pByteMessage', msg, MSG_BYTES, 'ref'),
                 ('dwSize', b_dws, 4, 'val')])

    area_field = EXE_AREA_FIELD
    nchars = EXE_NCHARS
    master = EXE_MASTER
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        # exe CChitin::cNetwork 0x952 + CNetwork members fold to the exe
        # absolute byte offsets; ours must fold to the same addresses
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        # ours' CGameArea tail drift, read live: exe 0xAE6, ours 0xAF8
        # (+0x12 uniform after the CInfinity/CVisibilityMap packs shrank
        # the embeds; CGameArea itself was never packed, so per-side
        # planting absorbs it)
        ga = layout.our_offsets(pdb, 'CGameArea')
        area_field = ga['field_AE6'][0]
        assert area_field == 0xAF8, hex(area_field)
        nchars = ga['m_nCharacters'][0]     # ours 493 == exe 0x1ED
        master = layout.our_offsets(
            pdb, 'CInfGame')['m_pGameAreaMaster'][0]
        assert master == EXE_MASTER, hex(master)  # now matches the exe

    # area blob: exe = its real STATICBUFFER; ours = STATICBUFFER symbol
    # minus ours' live marker offset, so the clear lands ON the symbol
    # (the image watch's ours address) -- ours-side offset never literal
    area = addrs['abuf_' + side] - (0 if side == 'orig' else area_field)

    # plants
    m.uc.mem_write(addrs['spec_' + side], pack('<I', MSG_LEN_OFF))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    mb = bytearray(MSG_BYTES)
    mb[0:3] = b'\xde\xad\xbe'          # inert header
    mb[MSG_LEN_OFF] = MSG_LEN
    mb[MSG_LEN_OFF + 1:MSG_LEN_OFF + 1 + MSG_LEN] = b'AR1000'
    m.uc.mem_write(msg, bytes(mb))
    # the watched marker byte, per side, planted 1: the yes arm CLEARS it
    # (00 on the watch), the no-vote arms leave it 1.  Plant at the byte
    # each side's arm touches: exe STATICBUF+0xAE6, ours blob+ours_field
    # (== the STATICBUFFER symbol, the image watch's ours address) --
    # unlike c43b680 the run does not write the watch byte on every set,
    # so the plant itself must land on it.
    m.uc.mem_write(area + (EXE_AREA_FIELD if side == 'orig' else area_field),
                   b'\x01')
    # m_nCharacters and the master pointer: exe offsets are literals from
    # the listing, ours' are the live PDB reads; dual-plant both when they
    # differ (m_nCharacters happens to sit at the same offset)
    m.uc.mem_write(area + EXE_NCHARS, bytes([inp['nchars']]))
    m.uc.mem_write(game + EXE_MASTER,
                   pack('<I', area if inp['master'] else 0))
    if side == 'ours':
        m.uc.mem_write(area + nchars, bytes([inp['nchars']]))
        m.uc.mem_write(game + master,
                       pack('<I', area if inp['master'] else 0))

    # GetArea: receiver = the native GetObjectGame result, const CString&
    # masked (stack temp); ret = the per-side area blob (or NULL for the
    # miss set).  inline_ok: the recorded ret is a per-side IMAGE address
    # ('0x%08x' normalization differs by construction, c46e130's
    # copy_ptr precedent), so the call is excluded from calls_eq; it is
    # still PROVEN indirectly -- the yes arm's marker clear derefs its
    # return, so a side that skipped it would write through garbage and
    # DIFF/ERROR.
    m.add_stub({'name': 'CInfGame::GetArea', 'kind': 'code',
                'addr': addrs['ga_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': area if inp['hit'] else 0},
                'inline_ok': True})

    # CBaldurMessage::SendDeleteAreaVote: THE vote observable, recorded
    # (not inline_ok) so every non-guard set proves it fires.  Receiver
    # compared (the same message object both sides); the sArea stack
    # temp masked (per-side address); bVote masked to its byte -- the
    # exe's vote-flag slot still holds the pushed-this value in its
    # upper bytes (0x43b144 push ecx / byte store at 0x43b134), ours'
    # codegen zero-extends (machine.py _rec_args' documented case).
    m.add_stub({'name': 'CBaldurMessage::SendDeleteAreaVote',
                'kind': 'code', 'addr': addrs['sdv_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, 0xFF],
                'default': {'ret': 0}})

    # CString dance: construct-with-length, two by-value copies (GetArea
    # + SendDeleteAreaVote temps), dtor -- inline_ok (invisible in call
    # lists; the objects themselves are never read because both callees
    # are stubbed)
    m.add_stub({'name': 'CString::CString(pch, len)', 'kind': 'code',
                'addr': addrs['ctwl_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::CString(copy)', 'kind': 'code',
                'addr': addrs['ctc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'inline_ok': True})

    return m
