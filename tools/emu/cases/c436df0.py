"""0x436DF0 CBaldurMessage::SendReformPartyAnnounceStatus() -> BOOLEAN.

The host's reform-party announcement (survey 128 lineage; ours
src/CMessage.cpp:7085, evidence docs/evidence/436DF0.md).  Row-9
sibling of 0x434EB0 ChapterAnnounceStatus (c434eb0) with the payload
cut down to a single TRUE byte and no resref:

    guards: session open [chitin+0x1032] AND hosting [+0x1033] --
      either false -> FALSE, no side effects at all.
    dwSize = sizeof(BOOLEAN) == 1 (both sides; compat/win_types.h
      typedef uint8_t BOOLEAN matches the exe's single-byte write).
    CreateBuffer inlined both sides over the `cmp STATICBUFFERSIZE`
      (exe dword [0x8ABE0C], asserted 0x4000 -> static arm; ours folds
      the constant) -- the 1-byte write lands in STATICBUFFER.
    *buf = TRUE (1).
    SSM(&nameTemp, 0x300, 113, 115, buf, 1): the empty recipient
      CString -- exe CString_Construct(&local "") in its frame, ours
      CString("") local -- pointers are per-side stack slots, masked;
      flags exe-or'd from image dwords [0x85E660]/[0x85E664] (asserted
      0x100/0x200), ours or'd from its named globals (asserted live);
      type/subtype exe .data bytes [0x84CFAD]=113/[0x84CFAF]=115
      (asserted), ours folded immediates -- compared UNMASKED; dwSize 1
      unmasked.
    DestroyBuffer: static -> no free either side (no stubs).
    1x CString dtor per side (the temp).  return TRUE (bails FALSE).

Image watch 'wxbuf' (4 bytes of STATICBUFFER: the TRUE byte plus
tail): exe 0x8D8FE4 vs ours ?STATICBUFFER@@3PAEA, zero-planted before
the run on both sides (c4369e0 rule).  No operator_new/operator_delete
stubs -- the alloc gate needs dwSize > 0x4000 (never reached).

Masks (width/frame only): SSM name temp pointer + buffer pointer
(per-side slots), ctor/dtor receivers.  Everything else unmasked: SSM
receiver (chitin+0x952), flags, type, subtype, dwSize.

Expected verdicts: happy EQUAL(state) (the TRUE byte compared in the
watched lane); closed/not-host EQUAL -- empty stream, FALSE.
"""

import struct
from pathlib import Path

EXE_SMBUF = 0x8ABE0C      # STATICBUFFERSIZE dword (asserted 0x4000)
EXE_STATICBUF = 0x8D8FE4  # STATICBUFFER
EXE_SAL = 0x85E660        # SEND_ALL_PLAYERS dword (asserted 0x100)
EXE_SGA = 0x85E664        # SEND_GUARANTEED dword (asserted 0x200)
EXE_TYPE = 0x84CFAD       # MSG_TYPE_REFORMPARTY byte (asserted 113)
EXE_SUB = 0x84CFAF        # MSG_SUBTYPE_REFORMPARTY_ANNOUNCE_STATUS (115)
EXE_SSM = 0x7A84F0        # CNetwork::SendSpecificMessage
EXE_CTORLP = 0x7FCC88     # CString_Construct (registered thiscall)
EXE_DTOR = 0x7FCC1A       # CString_Destruct

CASE = {
    'name': 'CBaldurMessage::SendReformPartyAnnounceStatus',
    'short': 'host-only reform-party ping: single TRUE byte, all players',
    'exe': 0x436DF0,
    'ours': ('map',
             '?SendReformPartyAnnounceStatus@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': EXE_STATICBUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 4}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'ctorlp_orig': EXE_CTORLP,
        'ctorlp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'smbuf_orig': EXE_SMBUF,
        'sal_orig': EXE_SAL,
        'sal_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'sga_orig': EXE_SGA,
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'ty_orig': EXE_TYPE,
        'st_orig': EXE_SUB,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # no by-value args; identical allocation order both sides
    this = blk_alloc(CASE['this_size'])
    strb = blk_alloc(0x20)    # fake CStringData + chars (GetBuffer shape)
    chit = blk_alloc(0x1100)  # covers chitin+0x1032/0x1033
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x71'   # MSG_TYPE_REFORMPARTY
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x73'   # ..._ANNOUNCE_STATUS
        assert m.uc.mem_read(addrs['smbuf_orig'], 4) == \
            struct.pack('<I', 0x4000)   # STATICBUFFERSIZE
        assert m.uc.mem_read(addrs['sal_orig'], 4) == \
            struct.pack('<I', 0x100)    # SEND_ALL_PLAYERS
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)    # SEND_GUARANTEED
    else:
        assert m.uc.mem_read(addrs['sal_ours'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)

    # -- ours-side layout (live PDB): CNetwork embed + guard members -------
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == 0x1032
        assert net_rel + net['m_bIsHost'][0] == 0x1033

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
        m.uc.mem_write(chit + 0x1033, struct.pack('<B', inp['host']))
    if side == 'orig':
        m.uc.mem_write(EXE_STATICBUF, b'\x00' * 4)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 4)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952, flags 0x300, type 113, subtype 115,
                # dwSize 1 unmasked; name temp ptr + buffer ptr masked
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': addrs['ctorlp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],   # receiver per-side frame; "" literal
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the empty-static init of its local; ours default-ctors
        # the CString("") local's buffer header first (inline_ok: invisible)
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours calls what the exe inlines (pure reads scripted from inp)
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['host']},
                    'inline_ok': True})
    return m


SETS = {
    # reaching: guard passes, TRUE byte written, SSM fired, TRUE returned
    'happy':    dict(open=1, host=1),
    # bail arms: guard fails, no buffer write, no SSM, FALSE
    'closed':   dict(open=0, host=1),
    'not-host': dict(open=1, host=0),
}
