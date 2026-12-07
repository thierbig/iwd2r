"""0x5596A0 CWorldMap::GetAreaIndex(DWORD nMap, const CResRef& cResArea,
DWORD& nArea) -- world-map area lookup (evidence docs/evidence/5596A0.md;
scratch listings /tmp/task97-nsb10/{exe,ours}-5596A0.txt, all addresses
listing-verified).

Shape (exe, frame F = esp after the 4 callee-saved pushes; args nMap
[F+0x30], &cResArea [F+0x34], &nArea [F+0x38]):
  1. GetResRef(&cResArea) -> LPCTSTR; CString_Construct builds the Find
     key sLookup over the REUSED &cResArea arg slot (VC6 arg-slot reuse;
     VC6 CString is one dword).
  2. recv = [g_pBaldurChitin 0x8CF6DC] -> [chitin+0x1C54] (GetObjectGame
     inlined) + 0x1A24 (CInfGame m_tAreaLoad nested) -> C2DArray::Find
     0x4037A0(flag 1, &pt, &sLookup); dec/neg/sbb/inc normalizes al to
     0/1; sLookup dtor; miss (0) = bare ret with nArea untouched.
  3. Hit: the exe INLINES C2DArray::GetAt -- movsx m_nSizeX (recv+0x20,
     WORD) jle 1 -> m_default (recv+0x1C); movsx m_nSizeY (recv+0x22),
     pt.y >= m_nSizeY (signed) or pt.y < 0 -> m_default; else element
     &m_pArray[1 + m_nSizeX*pt.y] ([recv+0x18] + 4*(1+nsx*pty); pt.x is
     forced to 1 by the caller at 0x559729).  v1 = that CString via
     operator=(const CString&) 0x7FCD07.
  4. Linear scan over m_pData[nMap]: stride 0xB8 (lea/shl/sub/shl =
     n*184, 0x55977c-84), m_nAreas dword at data+nMap*0xB8+0x20
     (0x559787, jbe = empty map misses); loop head 0x559793 RELOADS
     nMap from [esp+0x30] (raw bytes `8b 44 24 30` -- verified, an
     earlier scratch misdecode suggested [esp+0x14]; it is the nMap
     reload, identical to ours' [ebp+8] reload at 0x8536d7 -- NO
     divergence, no source fix).  Per record: temp = record via
     operator=(LPCTSTR) 0x7FCD57 -- the record's first 8 bytes ARE
     CWorldMapArea::m_resCurrentArea's inline CResRef buffer, so the
     record pointer doubles as LPCTSTR; seed dword from global
     [0x8C1758] written into the temp slot first is dead (the stub
     overwrites temp.data).  strcmp(v1.data, temp.data) 0x7E7A54 native
     cdecl; on hit nArea = i through &nArea, ret 1; miss after
     m_nAreas: ret 0.  Record stride 0xF0 (add ebp,0xf0 0x5597e6).

Ours (0x8535d0, ebp frame): identical shape with the same members read
at [esi+0x10]/[esi+0x14]; calls the REAL C2DArray::Find 0x4691d0 and
C2DArray::GetAt 0x469490 (recv = game + live nested
CInfGame.(m_ruleTables,m_tAreaLoad)), real CStringCompare 0x900440
cdecl (arg1 = v1.data, arg2 = temp.data -- same operand order as the
exe's strcmp), loop temp constructed over the REUSED &cResArea slot,
strides baked as the same literals (imul ecx,edx,0xb8 @0x853684,
add ebx,0xf0 @0x8536d1 -- the exe literals below are the exe mandate,
and a rebuild that moves ours' layout flips these sets to DIFF, which
the sweep catches).

Fixture: chitin/game seam per side (exe frozen 0x1C54; ours live
CBaldurChitin::m_pObjectGame -- plant at live, ours' baked accessor
literal agrees because PDB and binary build together); C2DArray recv
planted per side (exe recv+0x18/1C/20/22, ours live C2DArray offsets);
slots = 64 element CStrings all pointing at one name buffer; data blob
2 x 0xB8 with m_nAreas per side's live offset; two 4 x 0xF0 record
pools with names at record+0.  Strides/counts/names are inp-INDEPENDENT
in size, so deterministic blk_alloc lands both sides at identical
addresses.  Blob plants are 'other'-region (exempt from the state
compare); the compared payload is returns, calls, and the &nArea ref
block (preset sentinel 0x51515151 -- hit overwrites with i, miss must
leave it).

Stubs: Find STRICT with arg_masks [0,...] masking the receiver (exe
game+0x1A24 vs ours game+0x1A10) -- the Find result is scripted anyway;
the loop operator=(LPCTSTR) STRICT as assign_ecx deref=False (both
sides' loop temps live in reused STACK arg slots, exempt); v1's
operator=(const CString&) STRICT as assign_ecx deref=True with the src
arg masked (element/m_default addresses sit 0x14 apart between sides;
selection correctness is still pinned downstream by the strcmp operand
order + loop iteration counts); CString dtor / exe CString_Construct /
exe GetResRef / ours GetResRefStr / ours default ctor inline_ok.
strcmp/CStringCompare and ours' real Find/GetAt/GetObjectGame run
NATIVE -- GetAt's inlined-fallback parity (m_nSizeX<=1 || pt.y>=nsy ||
pt.y<0, all signed) is exactly what the fallback sets test; a mismatch
surfaces as DIFF and is a finding.

SETS cover: hit at i=0, hit at i=3 (last of 4), hit mid-scan, scan miss
(past m_nAreas -- nArea sentinel must survive), Find miss (zero
GetAt/operator= calls: the all-zero stub log is the detector), m_nAreas
0, in-array hit vs m_default fallback hit (nsx=1), fallback via
pt.y >= m_nSizeY, fallback via pt.y = -1 (pty 0xFFFFFFFF signed),
fallback via nsx = 0, map-1 hit (different m_ppAreas pool), map-1
stride miss (record matches but beyond m_nAreas[1]), and the
empty-string vs empty-record hit.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch listing, evidence
# 5596A0.md)
EXE_G_GAME_MEMBER = 0x1C54    # `mov ecx,[ecx+0x1c54]` 0x5596e6
EXE_TAREALOAD = 0x1A24        # `add ecx,0x1a24` 0x5596f4
EXE_C2D_M_PARRAY = 0x18       # `mov ecx,[ecx+0x1a3c]` 0x559756
EXE_C2D_M_DEFAULT = 0x1C      # `lea eax,[ecx+0x1a40]` 0x559765
EXE_C2D_M_NSX = 0x20          # `movsx eax,word [ecx+0x1a44]` 0x559737
EXE_C2D_M_NSY = 0x22          # `movsx esi,word [ecx+0x1a46]` 0x559743
EXE_MAP_STRIDE = 0xB8         # lea/shl/sub/shl = n*184 0x55977c-84
EXE_MAP_NAREAS = 0x20         # `cmp [edx+esi+0x20],ebp` 0x559787
EXE_REC_STRIDE = 0xF0         # `add ebp,0xf0` 0x5597e6
EXE_NAREAS_MAX = 4            # fixture record-pool depth

CASE = {
    'name': 'CWorldMap::GetAreaIndex',
    'short': 'CWorldMap::GetAreaIndex',
    'exe': 0x5596A0,
    'ours': ('map', '?GetAreaIndex@CWorldMap@@QAEHIABVCResRef@@AAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': ('m_pData', 'm_ppAreas'),
    'field_mapped': False,
    'extra': {
        'find_orig': 0x4037A0,
        'find_ours': ('map', '?Find@C2DArray@@QBEEAAVCString@@AAVCPoint@@E@Z'),
        'oplp_orig': 0x7FCD57,
        'oplp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'opas_orig': 0x7FCD07,
        'opas_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'resref_orig': 0x78AA20,
        'resref_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
        'ctorlp_orig': 0x7FCC88,
        'dctor_ours': ('map', '??0CString@@QAE@XZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u32',
}


def _pad8(s):
    b = s.encode('ascii', 'replace')[:7]
    assert len(b) <= 7, s
    return b + b'\0' * (8 - len(b))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # allocation order is inp-independent (fixed sizes) so both sides
    # land at identical blob addresses
    res_b = blk_alloc(8)              # cResArea: inline CResRef buffer
    m.uc.mem_write(res_b, _pad8(inp['name']))
    narea_b = blk_alloc(4)
    m.uc.mem_write(narea_b, struct.pack('<I', 0x51515151))
    nmap_b = blk_alloc(4)
    m.uc.mem_write(nmap_b, struct.pack('<I', inp['nMap'] & 0xFFFFFFFF))
    chitin = blk_alloc(0x1C60)
    game = blk_alloc(0x2000)
    slots = blk_alloc(0x100)          # 64 element CStrings (dword each)
    defbuf = blk_alloc(8)             # m_default's buffer
    m.uc.mem_write(defbuf, _pad8(inp['defname']))
    lookbuf = blk_alloc(8)            # every in-array element's buffer
    m.uc.mem_write(lookbuf, _pad8(inp['name']))
    data = blk_alloc(2 * EXE_MAP_STRIDE)
    pp = blk_alloc(2 * 4)
    pool0 = blk_alloc(EXE_NAREAS_MAX * EXE_REC_STRIDE)
    pool1 = blk_alloc(EXE_NAREAS_MAX * EXE_REC_STRIDE)
    m.arg_blocks = [('nMap', nmap_b, 4, 'val'),
                    ('cResArea', res_b, 8, 'ref'),
                    ('nArea', narea_b, 4, 'ref')]

    # this: m_pData / m_ppAreas at live offsets (exe side = listing
    # 0x559779/0x559797 literals 0x10/0x14, ours side = PDB)
    off = ctx['off'][side]
    m.set_this(off['m_pData'], struct.pack('<I', data))
    m.set_this(off['m_ppAreas'], struct.pack('<I', pp))

    # per-side seam + C2DArray plant
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER,
                       struct.pack('<I', game))
        recv = game + EXE_TAREALOAD
        c2d = {'m_pArray': EXE_C2D_M_PARRAY, 'm_default': EXE_C2D_M_DEFAULT,
               'm_nSizeX': EXE_C2D_M_NSX, 'm_nSizeY': EXE_C2D_M_NSY}
        nareas = EXE_MAP_NAREAS
        nameoff = 0                  # m_resCurrentArea at record+0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        assert ch + 4 <= 0x1C60, hex(ch)
        m.uc.mem_write(chitin + ch, struct.pack('<I', game))
        recv = game + layout.nested_offset(
            pdb, 'CInfGame', ('m_ruleTables', 'm_tAreaLoad'))
        c2d = {k: v[0] for k, v in
               layout.our_offsets(pdb, 'C2DArray').items()}
        nareas = layout.our_offsets(pdb, 'CWorldMapData')['m_nAreas'][0]
        nameoff = layout.our_offsets(
            pdb, 'CWorldMapArea')['m_resCurrentArea'][0]
        assert nameoff == 0, hex(nameoff)
    for j, pool in ((0, pool0), (1, pool1)):
        m.uc.mem_write(pp + 4 * j, struct.pack('<I', pool))
        for i in range(EXE_NAREAS_MAX):
            rec = pool + i * EXE_REC_STRIDE
            m.uc.mem_write(rec + nameoff,
                           _pad8(inp['names'][i] if i < len(inp['names'])
                                 else ''))
    for j, n in enumerate(inp['counts']):
        m.uc.mem_write(data + j * EXE_MAP_STRIDE + nareas,
                       struct.pack('<I', n))
    for i in range(64):
        m.uc.mem_write(slots + 4 * i, struct.pack('<I', lookbuf))
    m.uc.mem_write(recv + c2d['m_pArray'], struct.pack('<I', slots))
    m.uc.mem_write(recv + c2d['m_default'], struct.pack('<I', defbuf))
    m.uc.mem_write(recv + c2d['m_nSizeX'],
                   struct.pack('<H', inp['nsx'] & 0xFFFF))
    m.uc.mem_write(recv + c2d['m_nSizeY'],
                   struct.pack('<H', inp['nsy'] & 0xFFFF))

    # C2DArray::Find: scripted result; writes pt through the &pt stack
    # arg; receiver masked (per-side game+nested)
    m.add_stub({'name': 'C2DArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'writes': [(1, [inp.get('ptx', 1) & 0xFFFFFFFF,
                                            inp['pty'] & 0xFFFFFFFF])],
                            'ret': inp['find']}})
    # loop temp = record via operator=(LPCTSTR): store the record pointer
    # as the temp's data dword (both temps live in reused stack arg
    # slots, exempt); ctor-returns-this
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['oplp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'ret': 'ecx'})
    # v1 = GetAt result via operator=(const CString&): copy the source's
    # data dword into [ECX]; src masked (element/m_default sit 0x14
    # apart between sides -- selection is pinned by the strcmp args and
    # the loop counts instead)
    m.add_stub({'name': 'CString::operator=(const CString&)',
                'kind': 'code', 'addr': addrs['opas_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'arg_masks': [None, 0],
                'ret': 'ecx'})
    # CString dtor: no-op, filtered from the call compare
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {}})
    if side == 'orig':
        # Find key construction: GetResRef -> char*, CString_Construct
        # over the reused arg slot
        m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                    'addr': addrs['resref_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': res_b}})
        m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['ctorlp_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                    'deref': False, 'inline_ok': True, 'ret': 'ecx'})
    else:
        # ours: default ctor for v1, then GetResRefStr is an sret call
        # (arg0 = &sArea): store the buffer pointer, return the sret slot
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['dctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {}})
        m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                    'addr': addrs['resref_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'writes': [(0, [res_b])]},
                    'ret': 'arg0'})
    # strcmp (exe 0x7E7A54) / CStringCompare (ours 0x900440, ILT
    # 0x417427) run NATIVE both sides, as do ours' real Find 0x4691d0 /
    # GetAt 0x469490 / GetObjectGame 0x48ef40
    return m


W = dict(name='AR1000', defname='ARDEF01',
         names=('AR1000', 'AR2000', 'AR3000', 'AR4000'),
         counts=(4, 4), nMap=0, find=1, pty=1, nsx=3, nsy=3)

SETS = {
    # hit at i=0 (first record matches; pt in-array: 1+3*1=4 < 64)
    'hit-first': dict(W),
    # hit at i=3, the last record of the pool
    'hit-last': dict(W, name='AR4000', names=('AR4000',)),
    # hit mid-scan (i=1, third name present but never reached)
    'hit-mid': dict(W, name='AR3000',
                    names=('AR1000', 'AR3000', 'ARB22')),
    # scan miss past m_nAreas: ret 0 and the nArea sentinel survives
    'loop-miss': dict(W, name='AR9999'),
    # Find miss: ret 0, zero GetAt/operator=(LPCTSTR) calls on both
    # sides -- the all-zero stub log is the detector
    'find-miss': dict(W, find=0),
    # m_nAreas[0] = 0: count guard misses before the first record
    'count-zero': dict(W, counts=(0, 4)),
    # nsx = 1 -> GetAt inlined-fallback (exe) / real GetAt (ours):
    # m_default wins, i=0 via the defname
    'fallback-default-hit': dict(W, nsx=1,
                                 names=('ARDEF01', 'X')),
    # pt.y = 5 >= m_nSizeY = 2 -> fallback
    'fallback-y-oob': dict(W, nsy=2, pty=5,
                           names=('ARDEF01',)),
    # pt.y = -1 (pty 0xFFFFFFFF signed) -> fallback
    'fallback-y-neg': dict(W, pty=0xFFFFFFFF,
                           names=('ARDEF01',)),
    # nsx = 0 -> movsx 0 <= 1 -> fallback
    'fallback-nsx-zero': dict(W, nsx=0, names=('ARDEF01',)),
    # map 1: different m_ppAreas pool, count 2, hit at i=1
    'map1-hit': dict(W, nMap=1, counts=(4, 2),
                     names=('AR0000', 'AR2000')),
    # map 1: record 2 matches but m_nAreas[1] = 2 stops the scan -> miss
    'map1-stride-miss': dict(W, nMap=1, counts=(4, 2),
                             names=('AR1000', 'AR2000', 'AR3000'),
                             name='AR3000'),
    # empty resref vs empty record 0: strcmp("","") == 0 -> hit i=0
    'hit-empty': dict(W, name='', names=('',)),
}
