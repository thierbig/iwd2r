"""0x77F940 CResCell::Parse(void* pData) -- parse a BAM image into members.

exe (listing /tmp/t209/77f940.txt): NULL -> return m_bParsed (0x50);
inline magic gates `cmp [pData],0x204d4142` ("BAM ") and
`cmp [pData+4],0x20203156` ("V1  ") -> fail path returns FALSE;
m_bCacheHeader (0x7E) == 0 -> fast path stores m_pBamHeader (0x54) =
pData, m_pFrames (0x5C) = pData+nTableOffset(+0xC), m_pSequences (0x60)
= +nTableOffset+nFrames(+0x8 word)*0xC, m_pFrameList (0x64) =
pData+nFrameListOffset(+0x14), m_bParsed=TRUE, m_pPalette (0x6A) =
pData+nPaletteOffset(+0x10) and returns TRUE.  Slow path:
CSingleLock(&field_20,FALSE)+Lock(INFINITE) (ctor 0x7e6cbb, Lock
0x7e6ce2, Unlock 0x7e6cf7 -- Unlock also runs via the inlined dtor),
UTIL_ASSERT(nTableOffset < m_nResSizeActual) [m_nResSizeActual at
this+0x1C], UTIL_ASSERT(!m_bParsing) [m_bParsing at this+0x7A],
m_bParsing=TRUE, then the three realloc arms (delete via 0x7fc984 /
new via 0x7fc95b, cdecl): frames when copy->nFrames (word +8) differs,
sequences when copy->nSequences (byte +0xA) differs, frame list when
m_nFrameListSize (word 0x68) differs from the sequence-table sum
(SEQUENCEENTRY.nFrames words at stride 4), and finally
m_pBamHeaderCopy (0x58) = new BAMHEADER (push 0x18) when NULL +
memcpy(header,0x18); tail stores m_pBamHeader=pData, m_pPalette,
m_bParsed=TRUE, m_bParsing=FALSE, Unlock.  ours (src/CResCell.cpp
Parse) is arm-for-arm the same, offsets pinned by static_assert.

Lock shape: exe calls its three CSingleLock wrappers natively; ours
inlines the compat CSingleLock and dispatches two vcalls (one Lock,
one Unlock) through the fake CCriticalSection vtable planted at
field_20 (slots critvt+4/+8 ours, critvt+0xC/+0x14 exe CSyncObject
layout) -- the critvt block is written with ALL FOUR slots on BOTH
sides so the compared heap matches while each side's dispatch shape
lands.  Exe wrappers are inline_ok stubs; ours' LOCKV/UNLOCKV vstubs
are inline_ok too, so the lock noise stays out of the compared call
list (c77f820 pattern).

new/delete are name-unified 'operator new'/'operator delete' stubs on
both sides with arg_masks [0]: the compared size/ptr args carry the
real check (nFrames*0xC, nSequences*4, sum*2, 0x18).  Per-set 'rets'
scripts hand out the scratch blocks in call order.  exe inlines all
memcpys (rep movs) -> ours' __imp__memcpy is an iat 'copy' stub,
inline_ok.  CUtil::UtilAssert is stubbed both sides noreturn
(ours is __declspec(noreturn): MSVC elides the continuation, exe's
call sites fall through -- the ps-slow-assert set relies on both
machines terminating at the same stub with the same masked args).
The wrong-var assert deviation (ours asserts m_pFrameList != NULL at
ChDataTypes.cpp:2971, exe asserts m_pBamHeaderCopy != NULL at 0xb9b)
is kept -- new never returns NULL in these fixtures so the assert
stays disarmed and the difference is not compared.
Ours-side offsets asserted via layout against the exe literals
(0x1C m_nResSizeActual via CRes, 0x50-0x7E members, field_20 0x20).
Sets: ps-null, ps-magic, ps-fast, ps-slow-fresh, ps-slow-keep,
ps-slow-realloc, ps-slow-framelist, ps-slow-assert.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCell::Parse',
    'short': 'ResCell::Parse',
    'exe': 0x77F940,
    'ours': ('map', '?Parse@CResCell@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x82,
    'members': ('m_bParsed', 'm_pBamHeader', 'm_pBamHeaderCopy',
                'm_pFrames', 'm_pSequences', 'm_pFrameList',
                'm_nFrameListSize', 'm_pPalette', 'm_bParsing',
                'm_bCacheHeader'),
    'field_mapped': False,
    'extra': {
        'unew_ours': ('map', '??2@YAPAXI@Z'),
        'unew_arr_ours': ('map', '??_U@YAPAXI@Z'),
        'udel_ours': ('map', '??3@YAXPAXI@Z'),
        'udel_arr_ours': ('map', '??_V@YAXPAX@Z'),
        'uassert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'mcpyiat_ours': ('import', 'memcpy'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO

    LOCKV = STUB_PAGE + 0x160
    UNLOCKV = STUB_PAGE + 0x180

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CResCell')
        for nm, x in (('m_bParsed', 0x50), ('m_pBamHeader', 0x54),
                      ('m_pBamHeaderCopy', 0x58), ('m_pFrames', 0x5C),
                      ('m_pSequences', 0x60), ('m_pFrameList', 0x64),
                      ('m_nFrameListSize', 0x68), ('m_pPalette', 0x6A),
                      ('m_bParsing', 0x7A), ('m_bCacheHeader', 0x7E)):
            assert co[nm][0] == x, (nm, hex(co[nm][0]))
        assert layout.our_offsets(
            pdb, 'CRes')['m_nResSizeActual'][0] == 0x1C
        assert layout.nested_offset(pdb, 'CResCell',
                                    ('field_20',)) == 0x20

    this = blk_alloc(CASE['this_size'])
    bam = blk_alloc(0x80)
    critvt = blk_alloc(0x10)
    s_f = blk_alloc(0x40)
    s_s = blk_alloc(0x20)
    s_l = blk_alloc(0x20)
    s_h = blk_alloc(0x20)
    nullcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', nullcell, 4, 'val') if inp['null']
                 else ('pData', bam, 0x80, 'ref')])

    # ---- this-resident state (identical writes both sides) ----
    m.set_this(0x50, p('<I', inp['parsed0']))
    m.set_this(0x54, p('<I', 0))
    m.set_this(0x58, p('<I', s_h if inp['pcopy'] else 0))
    m.set_this(0x5C, p('<I', s_f if inp['pfr'] else 0))
    m.set_this(0x60, p('<I', s_s if inp['pseq'] else 0))
    m.set_this(0x64, p('<I', s_l if inp['pfl'] else 0))
    m.set_this(0x68, p('<H', inp['nfls']))
    m.set_this(0x6A, p('<I', 0))
    m.set_this(0x7A, p('<I', 0))
    m.set_this(0x7E, p('<I', inp['cache']))
    m.set_this(0x1C, p('<I', inp['psz']))
    m.set_this(0x20, p('<I', critvt))

    # ---- BAM fixture ----
    if not inp['null']:
        bam_bytes = bytearray(0x80)
        bam_bytes[0x00:0x04] = b'XAM ' if inp['badmagic'] else b'BAM '
        bam_bytes[0x04:0x08] = b'V1  '
        bam_bytes[0x08:0x0A] = p('<H', inp['nfra'])      # nFrames
        bam_bytes[0x0A] = inp['nseq']                    # nSequences
        bam_bytes[0x0B] = 0x5A                           # nTransparentColor
        bam_bytes[0x0C:0x10] = p('<I', 0x18)             # nTableOffset
        bam_bytes[0x10:0x14] = p('<I', 0x54)             # nPaletteOffset
        bam_bytes[0x14:0x18] = p('<I', 0x44)             # nFrameListOffset
        # 3 FRAMEENTRYs at 0x18 (12 bytes each)
        for i in range(inp['nfra']):
            bam_bytes[0x18 + i * 0x0C:0x24 + i * 0x0C] = p(
                '<HHhhI', 16 + i, 24 + i, -(4 + i), 6 + i, 0x1000 * (i + 1))
        # 2 SEQUENCEENTRYs at 0x3C: nFrames 3 and 1 -> sum 4
        bam_bytes[0x3C:0x40] = p('<hH', inp['sq0'], 0)
        bam_bytes[0x40:0x44] = p('<hH', inp['sq1'], inp['sq0'])
        # 4 WORDs of frame list at 0x44
        bam_bytes[0x44:0x4C] = p('<4H', 0, 1, 2, 2)
        # palette at 0x54
        for i in range(4):
            bam_bytes[0x54 + i * 4:0x58 + i * 4] = p('<I', 0x03020100 + i)
        m.uc.mem_write(bam, bytes(bam_bytes))

    # scratch prefills (junk distinct from fixture data so a missing
    # copy shows up in final state; identical both sides)
    m.uc.mem_write(s_f, b'\xA1' * 0x40)
    m.uc.mem_write(s_s, b'\xA2' * 0x20)
    m.uc.mem_write(s_l, b'\xA3' * 0x20)
    m.uc.mem_write(s_h, b'\xA4' * 0x20)
    if inp['pcopy']:
        # BAMHEADER copy with the counts the FIXME skips compare against
        m.uc.mem_write(s_h + 0x08, p('<H', inp['cnf']))
        m.uc.mem_write(s_h + 0x0A, p('<B', inp['cns']))
        m.uc.mem_write(s_h + 0x0B, p('<B', 0x77))

    # critvt: all four slots on both sides -- ours dispatches +4 Lock /
    # +8 Unlock, the exe CSyncObject vtable puts Lock at +0xC, Unlock
    # at +0x14; identical bytes so the compared heap matches.
    m.uc.mem_write(critvt + 0x04, p('<I', LOCKV))
    m.uc.mem_write(critvt + 0x08, p('<I', UNLOCKV))
    m.uc.mem_write(critvt + 0x0C, p('<I', LOCKV))
    m.uc.mem_write(critvt + 0x14, p('<I', UNLOCKV))

    slots = {'f': s_f, 's': s_s, 'l': s_l, 'h': s_h}
    # ours' arms 1-3 allocate arrays through ??_U (operator new[]) and the
    # BAMHEADER copy through ??2 (scalar new) -- two hooks, two sequences;
    # the exe routes every allocation through one hook (0x7FC95B) in arm
    # order f,s,l,h.
    news_arr = [slots[c] for c in inp['news'] if c != 'h']
    news_scalar = [s_h] if 'h' in inp['news'] else []
    news = [slots[c] for c in inp['news']]

    # ---- stubs ----
    for spec in ({'name': 'CSingleLock::ctor', 'kind': 'code',
                  'addr': 0x7E6CBB, 'side': 'orig', 'conv': 'thiscall',
                  'nargs': 2, 'pop': 8, 'arg_masks': [None, None],
                  'inline_ok': True},
                 {'name': 'CSingleLock::Lock', 'kind': 'code',
                  'addr': 0x7E6CE2, 'side': 'orig', 'conv': 'thiscall',
                  'nargs': 1, 'pop': 4, 'arg_masks': [None],
                  'inline_ok': True, 'default': {'ret': 1}},
                 {'name': 'CSingleLock::Unlock', 'kind': 'code',
                  'addr': 0x7E6CF7, 'side': 'orig', 'conv': 'thiscall',
                  'nargs': 0, 'pop': 0, 'arg_masks': [None],
                  'inline_ok': True, 'default': {'ret': 1}},
                 {'name': 'operator new', 'kind': 'code',
                  'addr': 0x7FC95B, 'side': 'orig', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'arg_masks': [0],
                  'default': {'ret': 0},
                  'rets': news},
                 {'name': 'operator delete', 'kind': 'code',
                  'addr': 0x7FC984, 'side': 'orig', 'conv': 'cdecl',
                  'nargs': 2, 'pop': 0, 'arg_masks': [0, 0]},
                 {'name': 'CUtil::UtilAssert', 'kind': 'code',
                  'addr': 0x780C00, 'side': 'orig', 'conv': 'cdecl',
                  'nargs': 4, 'pop': 0,
                  'arg_masks': [0, 0, 0, 0],
                  'noreturn': True}):
        m.add_stub(spec)
    if side == 'ours':
        for spec in ({'name': 'CSingleLock::Lock', 'kind': 'code',
                      'addr': LOCKV, 'conv': 'thiscall',
                      'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                      'inline_ok': True, 'default': {'ret': 1}},
                     {'name': 'CSingleLock::Unlock', 'kind': 'code',
                      'addr': UNLOCKV, 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'arg_masks': [0],
                      'inline_ok': True, 'default': {'ret': 1}},
                     {'name': 'operator new', 'kind': 'code',
                      'addr': addrs['unew_ours'], 'conv': 'cdecl',
                      'nargs': 1, 'pop': 0, 'arg_masks': [0],
                      'default': {'ret': 0},
                      'rets': news_scalar},
                     {'name': 'operator new', 'kind': 'code',
                      'addr': addrs['unew_arr_ours'], 'conv': 'cdecl',
                      'nargs': 1, 'pop': 0, 'arg_masks': [0],
                      'default': {'ret': 0},
                      'rets': news_arr},
                     {'name': 'operator delete', 'kind': 'code',
                      'addr': addrs['udel_ours'], 'conv': 'cdecl',
                      'nargs': 2, 'pop': 0, 'arg_masks': [0, 0]},
                     {'name': 'operator delete', 'kind': 'code',
                      'addr': addrs['udel_arr_ours'], 'conv': 'cdecl',
                      'nargs': 2, 'pop': 0, 'arg_masks': [0, 0]},
                     {'name': 'CUtil::UtilAssert', 'kind': 'code',
                      'addr': addrs['uassert_ours'], 'conv': 'cdecl',
                      'nargs': 4, 'pop': 0,
                      'arg_masks': [0, 0, 0, 0],
                      'noreturn': True},
                     {'name': 'memcpy', 'kind': 'iat',
                      'addr': addrs['mcpyiat_ours'], 'conv': 'cdecl',
                      'nargs': 3, 'pop': 0, 'action': 'copy',
                      'inline_ok': True, 'default': {'ret': 0}}):
            m.add_stub(spec)
    return m


def _s(**kw):
    base = dict(null=False, badmagic=False, parsed0=1, cache=1,
                pcopy=False, pfr=False, pseq=False, pfl=False,
                psz=0x1000, nfra=3, nseq=2, sq0=3, sq1=1,
                cnf=3, cns=2, nfls=4, news=())
    base.update(kw)
    return base


SETS = {
    # NULL pData -> return m_bParsed (planted 1), nothing runs
    'ps-null': _s(null=True, parsed0=1),
    # bad magic -> FALSE
    'ps-magic': _s(badmagic=True),
    # m_bCacheHeader == 0 -> fast-path stores, no lock, no news
    'ps-fast': _s(cache=0),
    # slow, all member pointers NULL -> 4 news in arm order
    'ps-slow-fresh': _s(news=('f', 's', 'l', 'h')),
    # slow, everything present and matching -> all three FIXME skips
    'ps-slow-keep': _s(pcopy=True, pfr=True, pseq=True, pfl=True),
    # slow, copy counts all differ -> 3 deletes + 3 news, copy survives
    'ps-slow-realloc': _s(pcopy=True, pfr=True, pseq=True, pfl=True,
                          cnf=2, cns=1, nfls=2, news=('f', 's', 'l')),
    # slow, only the frame list differs -> arm 3 alone
    'ps-slow-framelist': _s(pcopy=True, pfr=True, pseq=True, pfl=True,
                            nfls=2, news=('l',)),
    # m_nResSizeActual < nTableOffset -> UTIL_ASSERT #1 fires on both
    # sides; both machines terminate at the noreturn UtilAssert stub
    'ps-slow-assert': _s(psz=0x10),
}
