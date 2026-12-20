"""0x5527E0 CVisibilityMap::Init(CGameArea*) — first-time map setup, both sides.

Covers: m_pSearchMap = &area->m_search (embedded CSearchBitmap; exe lea
[ebx+0x76C] at 0x552807 vs ours' nested_offset CGameArea.m_search — the
pointer value itself verifies the embedded member sits at the same offset);
width/height = trunc(nAreaX/32)+1 (exe cdq; and edx,0x1f; add eax,edx;
sar eax,5; inc eax — the and-edx is the negative-side correction, NOT a
ceil: for x>=0 it is floor(x/32)+1 and for x<0 the pair equals C++
truncating division, identical to ours' nAreaX/32+1 for all signed
inputs); m_nMapSize = w*h; operator new[] + zero fill (exe rep stosd +
rep stosb vs ours memset — IAT-stubbed fill; store order invisible to
final state); six m_aCharacterIds = INVALID_INDEX dwords (exe reads
image dword [0x851878] = 0xffffffff, verified, = ours'
CGameObjectArray::INVALID_INDEX, src/CGameObjectArray.cpp:43);
m_bOutDoor = header m_areaType & 1 (exe byte [ebx+0x40] vs ours' word
m_header.m_areaType).

EXCLUDED: the m_pMap != NULL entry arm fires UtilAssert(988, ...) whose
annotation args differ per side (c5525c0 rationale) — the delete-old-map
arm behind it (0x552843) is reachable only through that assert arm, so
all sets enter with m_pMap == NULL and operator_new is the only code stub.

Area-block fields are seeded at each side's own offsets: exe literals
(nAreaX word +0x54C, nAreaY word +0x550 — CInfinity embedded at +0x4CC,
m_areaType byte +0x40) vs ours' build-PDB nested offsets (ours reads
nAreaX/nAreaY as int, m_areaType as word).
"""
import struct

CASE = {
    'name': 'CVisibilityMap::Init',
    'short': 'Init(pArea) plants the search map, sizes and zeroes the tile map, '
             'fills six character slots, copies the outdoor bit',
    'exe': 0x5527E0,
    'ours': 'CVisibilityMap::Init',
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x60,
    'members': ('m_pMap', 'm_nWidth', 'm_nHeight', 'm_nMapSize'),
    'field_mapped': False,
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'mset_ours': ('import', 'memset'),  # ours-only inline plumbing
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    area = blk_alloc(0x800)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60,
                [('pArea', area, 4, 'ref')])

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        nax = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaX'))
        nay = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nAreaY'))
        atype = layout.nested_offset(pdb, 'CGameArea', ('m_header', 'm_areaType'))
        m.uc.mem_write(area + nax, struct.pack('<i', inp['nAreaX']))
        m.uc.mem_write(area + nay, struct.pack('<i', inp['nAreaY']))
        m.uc.mem_write(area + atype, struct.pack('<H', inp['areaType']))
    else:
        m.uc.mem_write(area + 0x54C, struct.pack('<h', inp['nAreaX']))
        m.uc.mem_write(area + 0x550, struct.pack('<h', inp['nAreaY']))
        m.uc.mem_write(area + 0x40, struct.pack('<B', inp['areaType']))

    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    # nAreaX/nAreaY are pixel dims; both sides compute width/height and size.
    'std-192x160':   {'nAreaX': 192, 'nAreaY': 160, 'areaType': 1},  # 7x6=42, outdoor
    'exact-96x32':   {'nAreaX': 96,  'nAreaY': 32,  'areaType': 0},  # 4x2=8, indoor
    'nonmult-33x65': {'nAreaX': 33,  'nAreaY': 65,  'areaType': 1},  # 2x3=6; discriminates
                                                                     # floor-vs-ceil misreads
    'small-32x32':   {'nAreaX': 32,  'nAreaY': 32,  'areaType': 0},  # 2x2=4
    'zero-0x0':      {'nAreaX': 0,   'nAreaY': 0,   'areaType': 1},  # 1x1=1, outdoor
}
