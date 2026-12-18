"""0x43B680 CBaldurMessage::DeleteArea(nMsgFrom, pByteMessage, dwSize) --
the SPEC-message "delete area" dispatcher (exe 0x43B680, ret 0xc; ours
CMessage.cpp:8849, evidence docs/evidence/43b680.md).

Shape, verified instruction-by-instruction against the exe listing
(/tmp/task97-nsb9h/exe-43b680.txt): SEH frame (handler 0x809858, never
invoked), guards [g_pChitin]+0x1032 != 0 (session open) else FALSE and
[chitin]+0x1033 != 1 (not hosting) else FALSE (shared bail tail
0x43b75f xor al,al / ret 0xc); then areaLen = pMsg[SPEC_MSG_HEADER_LENGTH]
(header length loaded from the global [0x85e670], image value 3),
CString(pMsg+4, areaLen) constructed INTO the pByteMessage arg slot
(stack-lane noise), a by-value copy for the callee, and
bDelete = pMsg[4 + areaLen]; GetObjectGame 0x40cb10 runs NATIVE both
sides (reads only [g_pBaldurChitin+0x1c54]; c430dc0 waiver-2 precedent),
GetArea 0x5b7510 (stubbed; receiver = the native result, sArea arg
masked -- it is a stack address): miss -> skip, return TRUE;
bDelete == 1 -> CScreenWorld::DeleteArea 0x693c60 on
[g_pBaldurChitin]+0x1c88 (receiver compared for real, area arg masked
-- per-side blob address); else the undelete marker byte
`pArea->field_AE6 = 1`; dtor 0x7fcc1a; return TRUE.

The layout offset is exercised head-on: exe CGameArea marker byte
at +0xAE6, ours at the same +0xAE6 post-task-107 (the old +0x12 ours
drift is gone; live-asserted in build).  field_map is NOT usable here
(layout.field_map('CGameArea') is empty), so the area blob is placed
per side so the write lands on a watched image address: exe's blob is
its real CGameContainer::STATICBUFFER at 0x8D8FE4 (0x4000, writable;
watch 'orig' = 0x8D8FE4+0xAE6 as a plain vanilla VA) and ours' blob is
?STATICBUFFER@CGameContainer@@2PAEA (0xECDC08, ours .data) minus OURS'
live field_AE6 offset read from the build PDB, so ours' write
lands exactly ON the named symbol, which the image watch reads via
('map', name) -- real byte-vs-byte comparison (c430dc0 waiver-1
standard).  Per-side image write addresses keep the write-seq entries
different, so the undelete set ceilings at EQUAL(state) (accepted by
sweep/gate) with the watch proving the byte; the other sets have no
image writes and go full EQUAL.  CString construct/copy/dtor are
inline_ok stubs both sides (c430dc0 waiver-7 precedent: keeps per-frame
stack addresses and ours' inlined-by-value-copy asymmetry out of the
call compare); GetArea returns the per-side area blob pointer, masked
at the DeleteArea arg slot.
"""

import struct
from pathlib import Path

EXE_SPEC_MSG = 0x85E670          # CNetwork::SPEC_MSG_HEADER_LENGTH (== 3)
EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_CH_WORLD = 0x1C88            # CBaldurChitin::m_pEngineWorld
EXE_GETAREA = 0x5B7510           # CInfGame::GetArea(CString)
EXE_DELETEAREA = 0x693C60        # CScreenWorld::DeleteArea(CGameArea*)
EXE_CTOR_LEN = 0x7FA7F5          # CString::CString(const char*, int)
EXE_CTOR_COPY = 0x7FC98F         # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A              # CString::~CString
EXE_STATIC_BUF = 0x8D8FE4        # exe CGameContainer::STATICBUFFER (0x4000)
EXE_AREA_FIELD = 0xAE6           # exe CGameArea undelete marker byte
MSG_LEN_OFF = 3                  # SPEC_MSG_HEADER_LENGTH
MSG_LEN = 6                      # "AR1000"
MSG_BYTES = MSG_LEN_OFF + 1 + MSG_LEN + 1          # 11: ..[3]=6 [4..9] [10]

CASE = {
    'name': 'CBaldurMessage::DeleteArea',
    'short': 'spec-message delete-area dispatcher: session/host guards, '
             'length-prefixed area resref out of the message, GetArea, '
             'then DeleteArea (bDelete) or the undelete marker byte',
    'exe': 0x43B680,
    'ours': ('map', '?DeleteArea@CBaldurMessage@@QAEEHPAEI@Z'),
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
        'da_orig': EXE_DELETEAREA,
        'da_ours': ('map', '?DeleteArea@CScreenWorld@@QAEXPAVCGameArea@@@Z'),
        'ctwl_orig': EXE_CTOR_LEN,
        'ctwl_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ctc_orig': EXE_CTOR_COPY,
        'ctc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctd_orig': EXE_DTOR,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # the area blob anchor: exe's real STATICBUFFER (its write lands at
        # +0xAE6 inside it); ours' STATICBUFFER minus ours' live field_AE6
        'abuf_orig': EXE_STATIC_BUF,
        'abuf_ours': ('map', '?STATICBUFFER@CGameContainer@@2PAEA'),
    },
}

W = dict(session=1, host=0, hit=1, bdel=0)
SETS = {
    'delete-hit': dict(W, bdel=1),     # bDelete == 1 -> CScreenWorld path
    'undelete-hit': dict(W, bdel=0),   # marker byte write (EQUAL(state) +
                                       # image watch: the live offset)
    'area-miss': dict(W, hit=0),       # GetArea -> NULL, skip, still TRUE
    'session-closed': dict(W, session=0),   # first guard -> FALSE
    'is-host': dict(W, host=1),             # second guard -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1032/0x1033, game 0x1C54,
    #                              world 0x1C88
    game = blk_alloc(0x10)       # pointer only: GetArea receiver (stubbed)
    world = blk_alloc(0x10)      # pointer only: DeleteArea receiver (stub)
    msg = blk_alloc(MSG_BYTES)
    b_nmsg = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pByteMessage', msg, MSG_BYTES, 'ref'),
                 ('dwSize', b_dws, 4, 'val')])

    area_field = EXE_AREA_FIELD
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
        assert bc['m_pEngineWorld'][0] == EXE_CH_WORLD
        # ours' CGameArea marker, read live: post-task-107 it sits AT the
        # exe offset 0xAE6 (0x43b731 movb $1,0xae6(%eax)) - the old +0x12 tail
        # drift is gone, both sides plant the same offset now
        area_field = layout.our_offsets(pdb, 'CGameArea')['field_AE6'][0]
        assert area_field == 0xAE6, hex(area_field)

    # area blob: exe = its real STATICBUFFER; ours = STATICBUFFER symbol
    # minus ours' live marker offset, so the write lands ON the symbol
    # (the image watch's ours address) -- ours-side offset never literal
    area = addrs['abuf_' + side] - (0 if side == 'orig' else area_field)

    # plants
    m.uc.mem_write(addrs['spec_' + side], pack('<I', MSG_LEN_OFF))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    m.uc.mem_write(chitin + EXE_CH_WORLD, pack('<I', world))
    mb = bytearray(MSG_BYTES)
    mb[0:3] = b'\xde\xad\xbe'          # inert header
    mb[MSG_LEN_OFF] = MSG_LEN
    mb[MSG_LEN_OFF + 1:MSG_LEN_OFF + 1 + MSG_LEN] = b'AR1000'
    mb[MSG_BYTES - 1] = inp['bdel']    # bDelete = pMsg[4 + areaLen]
    m.uc.mem_write(msg, bytes(mb))
    # the watched marker byte, per side: orig lands at STATICBUF+0xAE6,
    # ours at the STATICBUFFER symbol itself (area was pre-subtracted)
    m.uc.mem_write(area + EXE_AREA_FIELD, b'\x00')

    # GetArea: receiver = the native GetObjectGame result, const CString&
    # masked (stack temp); ret = the per-side area blob (or NULL for the
    # miss set).  inline_ok: the recorded ret is a per-side IMAGE address
    # ('0x%08x' normalization differs by construction, c46e130's
    # copy_ptr precedent), so the call is excluded from calls_eq; it is
    # still PROVEN indirectly -- both the DeleteArea arg and the
    # undelete marker write deref its return, so a side that skipped it
    # would write through garbage and DIFF/ERROR.
    m.add_stub({'name': 'CInfGame::GetArea', 'kind': 'code',
                'addr': addrs['ga_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': area if inp['hit'] else 0},
                'inline_ok': True})

    # CScreenWorld::DeleteArea: receiver = world (compares), area masked
    # (per-side blob address); recorded (not inline_ok) so the delete-hit
    # set proves the call happens
    m.add_stub({'name': 'CScreenWorld::DeleteArea', 'kind': 'code',
                'addr': addrs['da_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})

    # CString dance: construct-with-length, by-value copy, dtor --
    # inline_ok (invisible in call lists; the objects themselves are
    # never read because GetArea is stubbed too)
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
