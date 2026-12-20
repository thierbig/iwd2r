"""Differential emu case for CGameAreaNotes::GetNoteAt (exe 0x47BB40, ours
CGameAreaNotes.cpp GetNoteAt).

Map a click point to the area-note covering it:

    exe 0x47BB40:  mov eax,[esp+4]           ; pt (const CPoint&)
           0x47BB44:  mov edx,[eax] / mov eax,[eax+4]   ; pt->x, pt->y
           0x47BB4A:  mov esi,[ecx]           ; m_areaNoteGrid
           0x47BB4C:  mov edx,[esi+edx*4]     ; grid[x] -> row
           0x47BB4F:  mov edx,[edx+eax*4]     ; row[y] -> id
           0x47BB52:  cmp edx,-1 / je 0x47bb81   ; empty square -> NULL
           0x47BB57:  mov eax,[ecx+0x2c]      ; m_areaNoteList.m_nCount
           0x47BB5C:  test/je 0x47bb81        ; IsEmpty -> NULL
           0x47BB5E:  mov ecx,[ecx+0x24]      ; m_pNodeHead (count guards it)
           0x47BB61:  mov eax,[ecx+8]         ; eax = head->value
           0x47BB64:  cmp [eax+0xc], edx      ; value->m_id == id?
           0x47BB67:  je 0x47bb79             ; head hit -> return eax
           0x47BB69:  test ecx,ecx / je 0x47bb7d   ; walked off the tail
           0x47BB6D:  mov eax,ecx / mov eax,[eax+8]  ; eax = node->value
           0x47BB72:  cmp [eax+0xc], edx
           0x47BB75:  mov ecx,[ecx]           ; advance
           0x47BB77:  jne 0x47bb69
           0x47BB79:  test ecx,ecx / jne 0x47bb83  ; return eax (matched value)
           0x47BB7D:  test eax,eax / jne 0x47bb83  ; return eax
           0x47BB81:  xor eax,eax             ; only reached with value==NULL
           0x47BB83:  pop esi / ret 4

FINDING (confirmed in the listing before touching ours): the loop keeps
eax = current node's value across the advance at 0x47BB75, so when the
id matches no note the walk exits at 0x47BB69 with ecx==0 and falls to
0x47BB7D, which returns eax -- the LAST node's value -- because
0x47BB81's xor is only reachable when the last value pointer itself is
NULL.  A miss therefore yields the last note in m_areaNoteList, not
NULL.  Ours returned NULL on a miss; fixed to fall out of the walk with
the last examined note (the exe's 0x47BB7D path, keeping the grid -1
guard at 0x47BB52 and the IsEmpty guard at 0x47BB5C).

Fixtures.  GetNoteAt is pure over the planted blob -- the exe listing
contains zero call instructions, ours' compat shim methods are in-image
-- so there are NO stubs and the comparison is return value + unchanged
final state.  CGameAreaNotes plants: m_areaNoteGrid (exe +0x0, ours live
PDB), m_areaNoteList.m_pNodeHead (exe +0x24 = list +4) and .m_nCount
(exe +0x2C = list +0xC; the compat CList pins {+4 head, +8 tail, +0xC
count} exactly as c406250/c406170 planted it).  The grid is a real
DWORD** -- gw column pointers to gh-entry DWORD rows -- with every cell
0xFFFFFFFF except the set's overrides, so both double indirections are
genuinely dereferenced.  Nodes are {+0 pNext, +4 pPrev, +8 value} with
real backlinks (both images, MFC afxcoll.h layout); each value is a
zeroed 0x34-byte CAreaUserNote blob (c406250 preseed_heap payload
pattern) with m_id planted (exe +0xC, ours live PDB) -- the value
pointer is the RETURN value, so per-note distinct blobs make the ret
compare exact.  pt arrives through a 'val' arg cell (c4052d0 plumbing)
pointing at an 8-byte {x,y} blob (Windows POINT layout, both images).

Sets: empty square (-1, list present), matching id with an empty list
(IsEmpty guard), head hit, second-node hit, third-node hit at x=1, hit
at (x=1,y=1) for both indirections, two-note miss (exe -> second note),
single-note miss (exe -> that note).  Undriven, by design: m_nCount>0
with m_pNodeHead==NULL (both sides deref NULL -- corrupt-list UB) and
0x47BB81's xor arm (last node value == NULL, dead for real notes).

Precedents: c406250 (list planting + preseed payloads, no field_map),
c406170 ('val' arg cell + per-image PDB seams), c43a470 (CGameAreaNotes
symbol names on the map).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAreaNotes::GetNoteAt',
    'short': 'CGameAreaNotes::GetNoteAt',
    'exe': 0x47BB40,
    'ours': ('map',
             '?GetNoteAt@CGameAreaNotes@@QAEPAVCAreaUserNote@@ABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}

SETS = {
    # 'grid': {(x, y): id} overrides on an all--1 grid of dims (gw, gh).
    'neg1':        {'dims': (2, 2), 'pt': (1, 1), 'grid': {(1, 1): -1},
                    'ids': [5, 7]},
    'empty-list':  {'dims': (1, 1), 'pt': (0, 0), 'grid': {(0, 0): 5},
                    'ids': []},
    'head-hit':    {'dims': (1, 1), 'pt': (0, 0), 'grid': {(0, 0): 5},
                    'ids': [5]},
    'second-hit':  {'dims': (1, 1), 'pt': (0, 0), 'grid': {(0, 0): 7},
                    'ids': [5, 7]},
    'tail-hit3':   {'dims': (2, 1), 'pt': (1, 0), 'grid': {(1, 0): 9},
                    'ids': [3, 7, 9]},
    'big-xy':      {'dims': (2, 2), 'pt': (1, 1), 'grid': {(1, 1): 7},
                    'ids': [5, 7]},
    'miss':        {'dims': (1, 1), 'pt': (0, 0), 'grid': {(0, 0): 6},
                    'ids': [5, 7]},
    'miss-single': {'dims': (1, 1), 'pt': (0, 0), 'grid': {(0, 0): 6},
                    'ids': [5]},
}

# exe CGameAreaNotes (listing): m_areaNoteGrid +0x0, m_areaNoteList at
# +0x20 -> head +0x24, count +0x2C; CAreaUserNote::m_id +0xC.  Ours
# resolves all four live from the build PDB.
EXE_GRID = 0x0
EXE_HEAD = 0x24
EXE_COUNT = 0x2C
EXE_ID = 0xC


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    gw, gh = inp['dims']
    ids = inp['ids']

    this = blk_alloc(CASE['this_size'])
    pt = blk_alloc(8)
    ptc = blk_alloc(4)
    cols = blk_alloc(4 * gw)
    rows = [blk_alloc(4 * gh) for _ in range(gw)]
    nodes = [blk_alloc(12) for _ in ids]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', ptc, 4, 'val')])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c406250 precedent).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oc = layout.our_offsets(pdb, 'CGameAreaNotes')
        grid_off = oc['m_areaNoteGrid'][0]
        head = oc['m_areaNoteList'][0] + 4
        count = oc['m_areaNoteList'][0] + 0xC
        id_off = layout.our_offsets(pdb, 'CAreaUserNote')['m_id'][0]
    else:
        grid_off, head, count, id_off = EXE_GRID, EXE_HEAD, EXE_COUNT, EXE_ID

    # Note payloads: zeroed 0x34-byte CAreaUserNote blobs, m_id planted;
    # the blob address is the function's return value.
    values = [m.preseed_heap(0x34, b'\x00' * 0x33, 0) for _ in ids]
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        prev = nodes[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], prev,
                                         values[i] & 0xFFFFFFFF))
        m.uc.mem_write(values[i] + id_off, struct.pack('<I', ids[i]))

    # The grid: gw column pointers to gh DWORD rows, every cell -1 except
    # the set's overrides (both indirections really dereferenced).
    for x in range(gw):
        m.uc.mem_write(cols + 4 * x, struct.pack('<I', rows[x]))
        for y in range(gh):
            m.uc.mem_write(rows[x] + 4 * y, struct.pack('<I', 0xFFFFFFFF))
    for (x, y), v in inp['grid'].items():
        m.uc.mem_write(rows[x] + 4 * y, struct.pack('<I', v & 0xFFFFFFFF))

    # pt blob via the 'val' arg cell (c4052d0 plumbing).
    m.uc.mem_write(pt, struct.pack('<ii', *inp['pt']))
    m.uc.mem_write(ptc, struct.pack('<I', pt))

    # CGameAreaNotes fields: grid pointer, list head + count.
    m.uc.mem_write(this + grid_off, struct.pack('<I', cols))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + count, struct.pack('<I', len(ids)))

    return m
