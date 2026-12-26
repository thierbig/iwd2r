"""Differential emu case for CGameAreaNotes::GetNoteButtonText (exe
0x47BAD0, ours CGameAreaNotes.cpp GetNoteButtonText).

Translate a note id to its STRREF text: the exe (0x47BAD0) first asserts
m_bInitialized (`this+4`, 0x47BAD3 test / call CUtil::UtilAssert 0x780c00
with __LINE__ 0x449 = 1097 at 0x47BAEB, caller-cleans `add esp,0x10`),
then reads m_areaNoteList.m_nCount at `this+0x2C` (0x47BAF3) and returns
-1 when empty (`or eax,-1`, 0x47BAFA).  Otherwise it derefs m_pNodeHead
at `this+0x24` (0x47BB01, count guards it), takes the head node's value
(+8) and compares value->m_id (+0xC) against the argument (0x47BB0B); on
a match it returns value->m_note at +4 (0x47BB30).  The loop at 0x47BB10
compares the current node's value (0x47BB16/0x47BB19), advances with
`mov eax,[eax]` (0x47BB1C) and repeats while the compare misses.  When
the walk runs off the tail the path lands at 0x47BB20 with ecx holding
the LAST value and eax==NULL: 0x47BB20 re-compares that last value
(always a re-test of 0x47BB19's miss), 0x47BB25's `jne 0x47bb30` is dead
(0x47BB20 is only ever entered with eax==NULL), so a MISS returns -1 at
0x47BB29 -- UNLIKE sibling GetNoteAt 0x47BB40, which returns the last
examined note on a miss.  Ours (src/CGameAreaNotes.cpp
`// 0x47BAD0`) matches: assert, IsEmpty -1, walk returning m_note,
final -1.  Nothing to fix; this case pins the shape including the
assert arm.

Fixtures.  Pure over the planted blob apart from the assert: the exe
listing has one call (UtilAssert), ours' compat shim methods are
in-image, so the stub set is the UtilAssert PAIR (exe 0x780C00, ours
('map', ?UtilAssert@CUtil@@SAXHPBD00@Z), cdecl 4 args, arg_masks all
zero -- ours' __FILE__/__LINE__ strings differ by construction) marked
noreturn: the run ENDS at the call on whichever side fires, and the
harness compares the two terminations.  Plants are c47bb40's: m_bInitialized
(exe +0x4, ours live PDB), m_areaNoteList.m_pNodeHead (exe +0x24) and
.m_nCount (exe +0x2C), CPtrList nodes {+0 pNext, +4 pPrev, +8 value}
with real backlinks, zeroed 0x34-byte CAreaUserNote blobs via
preseed_heap with m_id (exe +0xC, ours live PDB) AND m_note (exe +0x4,
ours live PDB) planted -- distinct m_note STRREFs make the ret compare
exact ('u32').  No CPoint here: the id arrives directly in [esp+4].

Sets: empty-list (-1), head/second/third hits (distinct m_note per
depth), two misses (-1 both -- pinning that GetNoteButtonText, unlike
GetNoteAt, has NO last-value quirk), id 0 valid hit, and the assert arm
(m_bInitialized 0 with a matching note -> both sides terminate in
UtilAssert).  Undriven by design: count>0 with head NULL (both sides
derefs NULL) and 0x47BB25's dead jne arm.

Precedents: c47bb40 (list planting + preseed payloads), c4808a0
(UtilAssert stub pair shape).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAreaNotes::GetNoteButtonText',
    'short': 'CGameAreaNotes::GetNoteButtonText',
    'exe': 0x47BAD0,
    'ours': ('map', '?GetNoteButtonText@CGameAreaNotes@@QAEII@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'empty-list':  {'ids': [], 'notes': [], 'id': 5, 'init': 1},
    'head-hit':    {'ids': [5], 'notes': [0x1111], 'id': 5, 'init': 1},
    'second-hit':  {'ids': [5, 7], 'notes': [0x1111, 0x2222], 'id': 7,
                    'init': 1},
    'third-hit':   {'ids': [3, 7, 9], 'notes': [0xA, 0xB, 0xC], 'id': 9,
                    'init': 1},
    'miss':        {'ids': [5, 7], 'notes': [0x1111, 0x2222], 'id': 6,
                    'init': 1},
    'miss-single': {'ids': [5], 'notes': [0x1111], 'id': 6, 'init': 1},
    'id0-hit':     {'ids': [0], 'notes': [0x3333], 'id': 0, 'init': 1},
    'assert':      {'ids': [5], 'notes': [0x1111], 'id': 5, 'init': 0},
}

# exe CGameAreaNotes (listing 0x47BAD0): m_bInitialized +0x4,
# m_areaNoteList at +0x20 -> head +0x24, count +0x2C; CAreaUserNote
# m_note +0x4, m_id +0xC.  Ours resolves all five live from the PDB.
EXE_INIT = 0x4
EXE_HEAD = 0x24
EXE_COUNT = 0x2C
EXE_NOTE = 0x4
EXE_ID = 0xC


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']

    this = blk_alloc(CASE['this_size'])
    nodes = [blk_alloc(12) for _ in ids]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])  # the id arrives in [esp+4], no arg cells

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c47bb40 precedent).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oc = layout.our_offsets(pdb, 'CGameAreaNotes')
        init = oc['m_bInitialized'][0]
        head = oc['m_areaNoteList'][0] + 4
        count = oc['m_areaNoteList'][0] + 0xC
        unc = layout.our_offsets(pdb, 'CAreaUserNote')
        note_off = unc['m_note'][0]
        id_off = unc['m_id'][0]
    else:
        init, head, count = EXE_INIT, EXE_HEAD, EXE_COUNT
        note_off, id_off = EXE_NOTE, EXE_ID

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})

    # Note payloads: zeroed 0x34-byte CAreaUserNote blobs, m_id + m_note
    # planted; m_note is the function's return value.
    values = [m.preseed_heap(0x34, b'\x00' * 0x33, 0) for _ in ids]
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        prev = nodes[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], prev,
                                         values[i] & 0xFFFFFFFF))
        m.uc.mem_write(values[i] + id_off, struct.pack('<I', ids[i]))
        m.uc.mem_write(values[i] + note_off,
                       struct.pack('<I', inp['notes'][i]))

    m.uc.mem_write(this + init, struct.pack('<I', inp['init']))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + count, struct.pack('<I', len(ids)))

    return m
