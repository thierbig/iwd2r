"""0x549110 CSearchRequest::CSearchRequest(const CSearchRequest&) -> this.

Vanilla (0x549110-0x549281, ret 4): copies src=[esp+0x14] into this=ecx
(ebp) field-wise -- m_serviceState +0x00 = 0 (reset, 0x54911A),
m_removeSelf +0x0A dword = src's (0x54911E), m_frontList +0x0E = 0 (reset),
m_searchBitmap +0x10 = src's pointer raw (0x549128), m_terrainTable[16]
+0x14 as four dword loads/stores (0x54912E-0x549147), m_pathSmooth +0x24 =
src's, +0x02 dword = 0 (m_collisionSearch+m_collisionDelay reset),
m_exclusiveTargetPoints +0x28 = src's, +0x30/+0x34 = (-1,-1) via
`or eax,-1` (0x54915C -- reset, NOT copied), m_sourceId +0x2C = src's
(0x549162).  Then the three dynamic arrays: m_nPartyIds +0x07 /
m_partyIds +0x38 zeroed first (0x549170/0x549174); if src's count byte >
0 (0x549177 mov al,[ebx+7]; test; jbe) operator new 0x7FC95B(n*4) ->
+0x38, count copied to +0x07, and n*4 bytes copied by inlined rep
movsd/movsb (0x5491A7-0x5491B6); the same shape for m_nTargetIds +0x08 /
m_targetIds +0x3C (0x5491C3-0x549204) and m_nTargetPoints +0x09 /
m_targetPoints +0x40 with POINT stride (shl eax,3, 0x54921B-0x549240s).
Tail: m_minNodes/m_maxNodes/m_minNodesBack/m_maxNodesBack +0x44..+0x50
dword copies (0x549252-0x549267), m_bBump +0x54 = src's, m_searchRc +0x58
and m_nPath +0x5A = 0, m_pPath +0x5C = 0 (esi=0), returns eax = this
(0x54927D).  m_sourceSide +0x06 is left untouched by both exe and ours --
the only field neither copy ctor writes.
Ours (src/CSearchBitmap.cpp:773, map ??0CSearchRequest@@QAE@ABV0@@Z): the
same resets and copies, `new LONG[n]` / `new POINT[n]` for the arrays and
memcpy for the array bodies and m_terrainTable; minNodes/maxNodes family
copied verbatim; m_bBump copied; same -1/-1 sourcePt reset.

Fixture: no struct layout is touched; no globals and no frame-rate call
exist in the copy ctor (the minima are copied, not computed).  The src
object is an arg cell ('ref' -> its address is the stack arg) seeded per
set: distinct terrain bytes, sentinel pointers (searchBitmap 0xCAFE0000,
pPath 0xBEEF0000), sourcePt (-2,-3) to prove the -1/-1 reset, count bytes
and three backing buffers with per-element sentinel dwords/POINTs (NULL
and n=0 in the sets that exercise the skip arms).  Stubs: operator new
KEPT on both sides (exe 0x7FC95B cdecl pop 0; ours' ??_U@YAPAXI@Z) with
action 'bump_new' so each allocation returns a fresh zeroed block from
the same bump sequence on both sides and its size/ret lanes compare;
memcpy ours-only inline_ok with action 'copy' (the exe inlines rep
movs at 0x5491AF/0x5491FB/0x549237).  thiscall, returns 'ptr'.
"""

CASE = {
    'name': 'CSearchRequest::CSearchRequest',
    'short': 'SearchRequest::copyctor',
    'exe': 0x549110,
    'ours': ('map', '??0CSearchRequest@@QAE@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchRequest',
    'this_size': 0x60,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',
    'extra': {
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??_U@YAPAXI@Z'),
        'memcpy_ours': ('map', '_memcpy'),
    },
}


def _src_bytes(inp, pbuf, ibuf, tbuf):
    import struct
    b = bytearray(0x60)
    b[0x00] = 0x77                       # m_serviceState: reset to 0
    b[0x01] = 0x11                       # m_collisionDelay: reset to 0
    struct.pack_into('<I', b, 0x02, 0x22)     # collisionSearch: reset to 0
    b[0x06] = 0x02                       # m_sourceSide: NOT copied
    struct.pack_into('<I', b, 0x0A, 1)        # m_removeSelf: copied
    b[0x0E] = 0x5A                       # m_frontList: reset to 0
    struct.pack_into('<I', b, 0x10, 0xCAFE0000)   # m_searchBitmap: copied
    b[0x14:0x24] = bytes((i * 13 + 7) & 0xFF for i in range(16))
    struct.pack_into('<I', b, 0x24, 1)        # m_pathSmooth: copied
    struct.pack_into('<I', b, 0x28, 1)        # m_exclusiveTargetPoints
    struct.pack_into('<I', b, 0x2C, 0x7F234)  # m_sourceId: copied
    struct.pack_into('<ii', b, 0x30, -2, -3)  # m_sourcePt: reset -1/-1
    struct.pack_into('<B', b, 0x07, inp['np'])
    struct.pack_into('<B', b, 0x08, inp['nt'])
    struct.pack_into('<B', b, 0x09, inp['npt'])
    struct.pack_into('<I', b, 0x38, pbuf)     # m_partyIds
    struct.pack_into('<I', b, 0x3C, ibuf)     # m_targetIds
    struct.pack_into('<I', b, 0x40, tbuf)     # m_targetPoints
    struct.pack_into('<iiii', b, 0x44, inp['mn'], inp['mx'],
                     inp['mnb'], inp['mxb'])
    struct.pack_into('<I', b, 0x54, 1)        # m_bBump: copied
    struct.pack_into('<h', b, 0x58, 7)        # m_searchRc: reset 0
    struct.pack_into('<h', b, 0x5A, 9)        # m_nPath: reset 0
    struct.pack_into('<I', b, 0x5C, 0xBEEF0000)   # m_pPath: reset NULL
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    src = blk_alloc(CASE['this_size'])
    np_, nt, npt = inp['np'], inp['nt'], inp['npt']
    pbuf = blk_alloc(max(np_ * 4, 1)) if np_ else 0
    ibuf = blk_alloc(max(nt * 4, 1)) if nt else 0
    tbuf = blk_alloc(max(npt * 8, 1)) if npt else 0
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('other', src, CASE['this_size'], 'ref')])
    if np_:
        m.uc.mem_write(pbuf, struct.pack(
            '<' + 'I' * np_, *(0x11100001 + i for i in range(np_))))
    if nt:
        m.uc.mem_write(ibuf, struct.pack(
            '<' + 'I' * nt, *(0x22200001 + i for i in range(nt))))
    if npt:
        m.uc.mem_write(tbuf, struct.pack(
            '<' + 'ii' * npt, *(v for i in range(npt)
                                for v in (0x33300001 + i, 0x44400001 + i))))
    m.set_arg('other', 0, _src_bytes(inp, pbuf, ibuf, tbuf))
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'kind': 'code',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'full':      {'np': 3, 'nt': 2, 'npt': 2, 'mn': 411, 'mx': 1611,
                  'mnb': 91, 'mxb': 401},
    'no-arrays': {'np': 0, 'nt': 0, 'npt': 0, 'mn': 400, 'mx': 1600,
                  'mnb': 100, 'mxb': 400},
    'single':    {'np': 1, 'nt': 0, 'npt': 1, 'mn': 405, 'mx': 1600,
                  'mnb': 95, 'mxb': 400},
}
