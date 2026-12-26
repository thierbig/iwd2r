"""0x434EB0 CBaldurMessage::ChapterAnnounceStatus(BYTE nChapter,
CResRef cResRef) -> BOOLEAN.

The host's chapter announcement (survey 121 lineage; ours
src/CMessage.cpp:6315, evidence docs/evidence/434EB0.md).  Sibling of
0x4369E0 MovieAnnounceStatus (c4369e0) -- same CString/static-buffer/SSM
machinery, different payload:

    guards: session open [chitin+0x1032] AND hosting [+0x1033] --
      either false -> FALSE, no side effects but the sResRef machinery.
    sResRef (CString local, exe inlines the empty-static init
      [0x8c1758], ours default-ctors it) <- CResRef::CopyToString
      (stubbed callee both sides, fake CStringData pointer through the
      out-param -- c511640 idiom) drives every later length/char read.
    dwSize = (len & 0xff) + 2; CreateBuffer: exe `cmp [0x8ABE0C], dwSize`
      (asserted 0x4000 -> the static arm) else operator_new; ours folds
      the constant -- static buffer both sides, new/delete unreachable
      at len <= 8 (no stubs, c4369e0 rule).
    buf[0] = nChapter (each side's own arg slot byte -- the exe reads
      param_1 BEFORE building the SSM name temp over that same slot,
      ours reads its arg too; the payload byte is what compares).
    buf[1] = (BYTE)len.
    copy len chars buf+2 <- GetBuffer(len) (stubbed, rets the fake
      data pointer): exe inline rep movsd/movsb, ours memcpy IAT thunk.
    SSM(&nameTemp, 0x300, 74, 97, buf, len + 2); name temp: exe
      CString_Construct builds it IN PLACE over the nChapter arg slot,
      ours materializes a CString("") local -- the pointers are
      per-side stack slots, masked; flags exe-or'd from image dwords
      [0x85E660]/[0x85E664] (asserted 0x100/0x200), ours or'd from its
      named globals (asserted live); type/subtype exe .data bytes
      [0x84CF5E]=74/[0x84CF60]=97 (asserted), ours folded immediates --
      args compared UNMASKED; dwSize len+2 unmasked.
    DestroyBuffer: static -> no free either side (no stubs).
    2x CString dtor per side (name temp + sResRef), one stub name.
    return TRUE (bails FALSE).

Image watch 'wxbuf' (9 bytes: nChapter, length byte, up to 8 chars):
exe 0x8D8FE4 vs ours ?STATICBUFFER@@3PAEA, zero-planted before the run
on both sides (ours' STATICBUFFER carries linker bytes at rest;
c4369e0 rule).  The payload bytes pin the wire content byte-for-byte.

Masks (width/frame only): CopyToString out-param (per-side frame),
GetBuffer this (per-side frame), SSM name temp pointer + buffer
pointer (per-side slots), both ctor/dtor receivers.  Everything else
unmasked: CopyToString receiver = the by-value CResRef's first dword
at entry+8 BOTH sides (two 'val' blobs), GetBuffer len arg, SSM
receiver (chitin+0x952), flags, type, subtype, dwSize.

Never reached (no stubs): operator_new/operator_delete (alloc gate
needs dwSize > 0x4000), both NULL-buffer arms (static address), ours'
/GS check (cmp-only over the intact cookie, c42adf0 lesson).

Expected verdicts: the four reaching sets EQUAL(state) (write
granularity differs in the watched window: exe rep-movs events vs
ours' single memcpy block); the two bail sets EQUAL -- one or two dtors
and an empty stream on each side.
"""

import struct
from pathlib import Path

EXE_SMBUF = 0x8ABE0C      # STATICBUFFERSIZE dword (asserted 0x4000)
EXE_STATICBUF = 0x8D8FE4  # STATICBUFFER
EXE_SAL = 0x85E660        # SEND_ALL_PLAYERS dword (asserted 0x100)
EXE_SGA = 0x85E664        # SEND_GUARANTEED dword (asserted 0x200)
EXE_TYPE = 0x84CF5E       # MSG_TYPE_CHAPTER byte (asserted 74)
EXE_SUB = 0x84CF60        # MSG_SUBTYPE_CHAPTER_ANNOUNCE_STATUS (asserted 97)
EXE_SSM = 0x7A84F0        # CNetwork::SendSpecificMessage
EXE_CTS = 0x78A9F0        # CResRef::CopyToString
EXE_GBUF = 0x7FCFFE       # CString::GetBuffer
EXE_CTORLP = 0x7FCC88     # CString_Construct (registered thiscall)
EXE_DTOR = 0x7FCC1A       # CString_Destruct

CASE = {
    'name': 'CBaldurMessage::ChapterAnnounceStatus',
    'short': 'chapter announce: host-only send of {nChapter, len, resref}',
    'exe': 0x434EB0,
    'ours': ('map', '?ChapterAnnounceStatus@CBaldurMessage@@QAEEEVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': EXE_STATICBUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 9}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'cts_orig': EXE_CTS,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'gbuf_orig': EXE_GBUF,
        'gbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        # one stub name per side: exe CString_Construct / ours
        # CString(LPCTSTR) build the SSM name temp
        'ctorlp_orig': EXE_CTORLP,
        'ctorlp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # image constants: asserted live, never planted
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

    name_bytes = inp['name'].encode('ascii')
    assert len(name_bytes) <= 8

    BLK_PTR[0] = BLK_LO
    # identical allocation order both sides; the by-value CResRef lives at
    # entry_esp+8 as two 4-byte 'val' blobs (nChapter at entry+4)
    this = blk_alloc(CASE['this_size'])
    b_chap = blk_alloc(4)
    b_rlo = blk_alloc(4)
    b_rhi = blk_alloc(4)
    strb = blk_alloc(0x20)    # fake CStringData + chars
    chit = blk_alloc(0x1100)  # covers chitin+0x1032/0x1033
    data_ptr = strb + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nChapter', b_chap, 4, 'val'),
                 ('rlo', b_rlo, 4, 'val'), ('rhi', b_rhi, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x4a'   # MSG_TYPE_CHAPTER
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x61'   # ..._ANNOUNCE_STATUS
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
    m.set_arg('nChapter', 0, struct.pack('<I', inp['chapter']))
    m.set_arg('rlo', 0, name_bytes[0:4].ljust(4, b'\0'))
    m.set_arg('rhi', 0, name_bytes[4:8].ljust(4, b'\0'))
    # fake CStringData: [ptr-8] = length (both sides' inline GetLength),
    # chars at ptr
    m.uc.mem_write(data_ptr - 8, struct.pack('<i', len(name_bytes)))
    m.uc.mem_write(data_ptr, name_bytes)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        # the exe's inlined session-accessor bytes (ours reads the same inp
        # values back from its GetSessionOpen/Hosting stubs)
        m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
        m.uc.mem_write(chit + 0x1033, struct.pack('<B', inp['host']))
    # zero the watched static-buffer windows BEFORE the run (see docstring)
    if side == 'orig':
        m.uc.mem_write(EXE_STATICBUF, b'\x00' * 9)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 9)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['cts_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],   # out-param &sResMovie: per-side frame
                'default': {'writes': [(0, [data_ptr])], 'ret': 0}})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['gbuf_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],   # this = per-side frame slot
                'rets': [data_ptr]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952, flags 0x300, type 74, subtype 97,
                # dwSize len+2 unmasked; name temp ptr + buffer ptr masked
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': addrs['ctorlp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],   # receiver per-side frame; "" literal
                'default': {'ret': 0}})
    # covers BOTH dtors (name temp + sResRef) -- same address per side
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        # the exe inlines the empty-static init of sResRef; ours calls the
        # default ctor (inline_ok: invisible in ours' compared stream)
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
        # vanilla inlines the resref copy (rep movsd + movsb); ours imports
        # memcpy through the vcruntime140 IAT (call -> jmp [slot])
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, host=1, chapter=6, name='chapr')

SETS = {
    # reaching: guard passes, buffer built, SSM fired, TRUE
    'happy':       dict(W),
    'name-8':      dict(W, name='MAXRESRF'),  # max in-bounds: 8-char copy
    'name-1':      dict(W, name='a'),         # movsb-only tail
    'name-empty':  dict(W, name=''),          # zero-length copy, dwSize 2
    # bail arms: guard fails, dtors only, FALSE
    'closed':      dict(W, open=0),
    'not-host':    dict(W, host=0),
}
