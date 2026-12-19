"""0x76B160 CSpawn::ExecuteSpawn(CGameArea* pArea) -> int (thiscall).

Gate arms driven:
  - area difficulty band: pArea header 0x4E vs 0x4C/0x4D picks field_13F/
    13F/141 (must be 1 else return 0);
  - SpawnFlags SPAWN_KEY_CONTROLLED + mpSearchKeyVar: GetGlobalVariable ->
    CVariable m_intValue, field_132 comparisons (<=/>=/==/!= field_136);
  - SPAWN_SEARCH_QTY_GLOBAL: NULL mpSearchQtyVar or value < 1 -> 0;
  - field_13E count: GetCountInRange (radius flag 8) / GetCountInPoly
    (region flag 4) / GetInfinity().nAreaX/Y poly, nFound vs mSearchQty;
  - nCreateQty: SPAWN_CREATE_SEARCH_QTY = nSearchQty-nFound, else
    SPAWN_QTY_GLOBAL (GetGlobalVariable deref, <1 -> 0), else mCreateQty;
  - SelectSpawnPoint <= 0 -> -1; mpSpawnPointStorage GetGlobalVariable
    writes the selected point word; SPAWN_DO_NOTHING -> 0.
The spawn loop itself (CCreatureFile/CGameSprite construction, area add)
is left undriven: sets stop at SPAWN_DO_NOTHING or nCreateQty == 0 (loop
skipped, returns 0).  CSpawn field offsets are identical in both images;
CInfinity sits at 0x4CC exe / PDB ours.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CSpawn::ExecuteSpawn',
    'short': 'CSpawn::ExecuteSpawn',
    'exe': 0x76B160,
    'ours': ('map', '?ExecuteSpawn@CSpawn@@QAEHPAVCGameArea@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CSpawn',
    'this_size': 0x150,
    'members': (),
    'field_mapped': True,
    'extra': {
        'ggv_orig': 0x4686C0,
        'ggv_ours': ('map', '?GetGlobalVariable@CGameAIBase@@SAPAVCVariable@@ABVCString@@0H@Z'),
        'gcr_orig': 0x46D390,
        'gcr_ours': ('map', '?GetCountInRange@CGameArea@@QAEHABVCPoint@@FABVCAIObjectType@@@Z'),
        'gcp_orig': 0x46D4D0,
        'gcp_ours': ('map', '?GetCountInPoly@CGameArea@@QAEHABVCRect@@ABVCAIObjectType@@@Z'),
        'ginf_ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ'),
        'ssp_orig': 0x76ADB0,
        'ssp_ours': ('map', '?SelectSpawnPoint@CSpawn@@QAEHPAVCGameArea@@ABVCRect@@H@Z'),
        'mset_ours': ('import', 'memset'),
        # ours' CVariable ctor / CString copies run through the ucrt
        # strncpy import (921959fdf); the exe's run its in-image
        # _strncpy.  Fixture sources are NUL-padded, so 'copy' is exact.
        'sncpy_ours': ('import', 'strncpy'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x150)
    areab = blk_alloc(0x600)
    pab = blk_alloc(4)
    sv1 = blk_alloc(0x20)
    sv2 = blk_alloc(0x20)
    sv3 = blk_alloc(0x20)
    var = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x150,
                [('pArea', pab, 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<I', areab))

    # area header + difficulty band: same offsets both images
    m.uc.mem_write(areab + 0x4C, struct.pack('<BBB', inp['b4c'], inp['b4d'],
                                             inp['b4e']))
    # CInfinity member: m_cInfinity 0x4CC exe / PDB ours
    if side == 'orig':
        off_inf = 0x4CC
    else:
        off_inf = 0x4D0
    m.uc.mem_write(areab + off_inf + 0x80, struct.pack('<i', inp.get('area_x', 5)))
    m.uc.mem_write(areab + off_inf + 0x84, struct.pack('<i', inp.get('area_y', 7)))

    # this fields: exe header offsets vs our PDB (post-0xE0 fields drift +2)
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        o = dict(flags=0x0C, search_qty=0x50, search_region=0x54,
                 key=0x64, qty=0x68, create_qty=0x80, cscope=0x84,
                 clabel=0x88, storage=0x11E, f132=0x132, f136=0x136,
                 f13a=0x13A, f13e=0x13E, f13f=0x13F, f140=0x140,
                 f141=0x141)
    else:
        import layout
        d = layout.our_offsets(pdb, 'CSpawn')
        o = dict(flags=d['SpawnFlags'][0], search_qty=d['mSearchQty'][0],
                 search_region=d['mSearchRegion'][0],
                 key=d['mpSearchKeyVar'][0], qty=d['mpSearchQtyVar'][0],
                 create_qty=d['mCreateQty'][0],
                 cscope=d['mpCreateQtyScope'][0],
                 clabel=d['mpCreateQtyLabel'][0],
                 storage=d['mpSpawnPointStorage'][0],
                 f132=d['field_132'][0], f136=d['field_136'][0],
                 f13a=d['field_13A'][0], f13e=d['field_13E'][0],
                 f13f=d['field_13F'][0], f140=d['field_140'][0],
                 f141=d['field_141'][0])
    m.uc.mem_write(this + o['flags'], struct.pack('<I', inp['flags']))
    m.uc.mem_write(this + o['search_qty'], struct.pack('<i', inp.get('search_qty', 5)))
    for i, v in enumerate(inp.get('search_region', (1, 2, 3, 4))):
        m.uc.mem_write(this + o['search_region'] + 4 * i, struct.pack('<i', v))
    m.uc.mem_write(this + o['key'], struct.pack('<I', sv1 if inp.get('key_var') else 0))
    m.uc.mem_write(this + o['qty'], struct.pack('<I', sv2 if inp.get('qty_var') else 0))
    m.uc.mem_write(this + o['create_qty'], struct.pack('<i', inp.get('create_qty', 0)))
    m.uc.mem_write(this + o['cscope'], struct.pack('<I', sv3))
    m.uc.mem_write(this + o['clabel'], struct.pack('<I', sv3))
    m.uc.mem_write(this + o['storage'], struct.pack('<I', sv3 if inp.get('storage') else 0))
    m.uc.mem_write(this + o['f132'], struct.pack('<i', inp.get('f132', 0)))
    m.uc.mem_write(this + o['f136'], struct.pack('<i', inp.get('f136', 0)))
    m.uc.mem_write(this + o['f13a'], struct.pack('<i', inp.get('f13a', 0)))
    m.uc.mem_write(this + o['f13e'], struct.pack('<B', inp.get('f13e', 0)))
    m.uc.mem_write(this + o['f13f'], struct.pack('<B', inp.get('f13f', 1)))
    m.uc.mem_write(this + o['f140'], struct.pack('<B', inp.get('f140', 1)))
    m.uc.mem_write(this + o['f141'], struct.pack('<B', inp.get('f141', 1)))
    m.uc.mem_write(var + 0x28, struct.pack('<i', inp.get('var_value', 0)))

    m.add_stub({'name': 'CGameAIBase::GetGlobalVariable', 'kind': 'code',
                'addr': addrs['ggv_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [0, 0, 0],
                'default': {'ret': var if inp.get('var_present', 1) else 0}})
    m.add_stub({'name': 'CGameArea::GetCountInRange', 'kind': 'code',
                'addr': addrs['gcr_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, 0xFFFF, 0],
                'default': {'ret': inp.get('count_range', 0)}})
    m.add_stub({'name': 'CGameArea::GetCountInPoly', 'kind': 'code',
                'addr': addrs['gcp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, 0],
                'default': {'ret': inp.get('count_poly', 0)}})
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': addrs['mset_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None, None, None], 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'strncpy', 'kind': 'iat',
                    'addr': addrs['sncpy_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None, None, None], 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['ginf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': areab + off_inf}, 'inline_ok': True})
    m.add_stub({'name': 'CSpawn::SelectSpawnPoint', 'kind': 'code',
                'addr': addrs['ssp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0, None],
                'default': {'ret': inp.get('select_ret', 1)}})
    return m


W = dict(b4c=1, b4d=2, b4e=3, f13f=1, f140=1, f141=1, flags=0,
         search_qty=5, create_qty=0, key_var=0, qty_var=0, storage=0,
         f132=0, f136=0, f13a=0, f13e=0, var_value=0, var_present=1,
         count_range=0, count_poly=0, select_ret=1)

SETS = {
    'band-below-deny': dict(W, b4c=2, b4d=3, b4e=1, f13f=0),
    'band-b-low': dict(W, b4c=2, b4d=3, b4e=2, f13f=1, f140=0),
    'band-high-allowed': dict(W, b4c=1, b4d=2, b4e=3, f141=1,
                              select_ret=1, create_qty=0),
    'band-high-deny': dict(W, b4c=1, b4d=2, b4e=3, f141=0),
    'key-mode0-pass': dict(W, flags=0x1, key_var=1, f132=0, var_value=5,
                           f136=3, create_qty=0),
    'key-mode0-fail': dict(W, flags=0x1, key_var=1, f132=0, var_value=3,
                           f136=3),
    'key-mode1-fail': dict(W, flags=0x1, key_var=1, f132=1, var_value=3,
                           f136=3),
    'key-mode2-eq-fail': dict(W, flags=0x1, key_var=1, f132=2, var_value=7,
                              f136=7),
    'key-mode3-eq-fail': dict(W, flags=0x1, key_var=1, f132=3, var_value=7,
                              f136=7),
    'key-var-null': dict(W, flags=0x1, key_var=1, f132=0, var_present=0,
                         f136=0),
    'qty-var-null': dict(W, flags=0x2, qty_var=0),
    'qty-var-zero': dict(W, flags=0x2, qty_var=1, var_value=0),
    'qty-var-ok': dict(W, flags=0x2, qty_var=1, var_value=4, create_qty=0),
    'search-radius-enough': dict(W, f13e=1, flags=0x8, count_range=5,
                                 search_qty=5),
    'search-radius-pass': dict(W, f13e=1, flags=0x8, count_range=2,
                               search_qty=5, create_qty=0),
    'search-region-pass': dict(W, f13e=1, flags=0x4, count_poly=1,
                               search_qty=5, create_qty=0),
    'search-area-poly-pass': dict(W, f13e=1, flags=0x1000000, count_poly=0,
                                  search_qty=5, create_qty=2),
    'create-search-qty': dict(W, f13e=1, flags=0x8 | 0x40 | 0x1000000,
                              count_range=1, search_qty=5),
    'create-qty-global-low': dict(W, flags=0x10, var_value=0),
    'create-qty-global-ok': dict(W, flags=0x10 | 0x1000000, var_value=4,
                                 select_ret=2),
    'select-fail': dict(W, select_ret=0),
    'select-fail-neg': dict(W, select_ret=-1),
    'do-nothing-storage': dict(W, flags=0x1000000, storage=1, select_ret=1),
    'do-nothing-no-storage': dict(W, flags=0x1000000, select_ret=1,
                                  create_qty=2),
}
