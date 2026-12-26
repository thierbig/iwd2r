"""0x76BD20 CSpawnPoint::IsInViewport(CGameArea*) (thiscall, 98B) vs ours.

exe: builds RECT {nCurrentX, nCurrentY,
                  nCurrentX + rViewPort.Width(), nCurrentY + rViewPort.Height()}
     on the stack and calls user32!PtInRect through its IAT (slot 0x8474F8).
     GetInfinity is fully inlined (reads CGameArea+0x4CC -> CInfinity fields
     rViewPort 0x48..0x54, nCurrentX 0x90, nCurrentY 0x94).
ours: src/CSpawn.cpp -- r.left = GetInfinity()->nCurrentX; ... ::PtInRect via
     the same user32 import (compat/win_types.h keeps ours on the import).
     ours calls the real CGameArea::GetInfinity -- stubbed one-sided
     (inline_ok) returning areab+off_inf; the exe has no such call.

Stub contract: PtInRect is stubbed identically on both sides (name, stdcall,
3 args, pop 12, arg0 -- the stack RECT pointer -- masked; args x/y compared).
Its return value is fixture-set per set to what the real predicate would
return for the planted rectangle, so both the call stream and the BOOL
propagation through both arms are measured.  Stack writes (the exe's RECT
construction) sit in the dropped stack lane on both sides.
"""
import struct

CASE = {
    'name': 'CSpawnPoint::IsInViewport', 'short': 'IsInViewport',
    'exe': 0x76BD20,
    'ours': ('map', '?IsInViewport@CSpawnPoint@@QAEHPAVCGameArea@@@Z'),
    'convention': 'thiscall', 'this_class': 'CSpawnPoint',
    'this_size': 0x10, 'members': ('mLocation',),
    'field_mapped': True, 'returns': 'u32',
    'extra': {
        'ptin_orig': 0x8474F8,  # exe IAT slot the call goes through
        'ptin_ours': ('import', 'PtInRect'),
        'ginf_ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ'),
    },
}

# nCurrentX, nCurrentY, viewport rect, point
SETS = {
    'inside':    {'curx': 100, 'cury': 50, 'vl': 10, 'vt': 20,
                  'vr': 300, 'vb': 200, 'px': 200, 'py': 150, 'ptin': 1},
    'outside-x': {'curx': 100, 'cury': 50, 'vl': 10, 'vt': 20,
                  'vr': 300, 'vb': 200, 'px': 5000, 'py': 60, 'ptin': 0},
    'outside-y': {'curx': 100, 'cury': 50, 'vl': 10, 'vt': 20,
                  'vr': 300, 'vb': 200, 'px': 200, 'py': 5000, 'ptin': 0},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pab = blk_alloc(0x800)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', pab, 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<I', pab))

    import layout
    from pathlib import Path
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'orig':
        off_inf = 0x4CC                       # exe CGameArea::m_cInfinity
        offv = {'left': 0x48, 'top': 0x4C, 'right': 0x50, 'bottom': 0x54}
        offx, offy = 0x90, 0x94               # exe CInfinity nCurrentX/Y
    else:
        off_inf = layout.our_offsets(pdb, 'CGameArea')['m_cInfinity'][0]
        offv = {f: layout.nested_offset(pdb, 'CInfinity', ('rViewPort', f))
                for f in ('left', 'top', 'right', 'bottom')}
        offx = layout.nested_offset(pdb, 'CInfinity', ('nCurrentX',))
        offy = layout.nested_offset(pdb, 'CInfinity', ('nCurrentY',))

    for f, key in (('left', 'vl'), ('top', 'vt'), ('right', 'vr'),
                   ('bottom', 'vb')):
        m.uc.mem_write(pab + off_inf + offv[f], struct.pack('<i', inp[key]))
    m.uc.mem_write(pab + off_inf + offx, struct.pack('<i', inp['curx']))
    m.uc.mem_write(pab + off_inf + offy, struct.pack('<i', inp['cury']))

    off = ctx['off'][side]
    m.uc.mem_write(this + off['mLocation'],
                   struct.pack('<ii', inp['px'], inp['py']))

    m.add_stub({'name': 'user32!PtInRect',
                'kind': 'iat',
                'addr': addrs['ptin_' + side],
                'conv': 'stdcall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0],
                'default': {'ret': inp.get('ptin', 0)}})
    if side == 'ours':
        # exe inlines GetInfinity; ours calls it -- one-sided record
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['ginf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': pab + off_inf}, 'inline_ok': True})
    return m
