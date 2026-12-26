"""Differential emu case for CGameAreaNotes::GetGridSquare (exe 0x47AE30,
ours CGameAreaNotes.cpp GetGridSquare).

Convert a map point to a note-grid cell index, with optional 4x zoom:

    exe 0x47AE30:  push esi / mov esi,ecx
    assert         mov eax,[esi+4] / test / jne 0x47AE53
                   push 0 / 0x8A85BC / 0x8A8588 / 0x17D   ; __LINE__ 381
                   call 0x780C00 (CUtil::UtilAssert) / add esp,0x10
    a3?            mov eax,[esp+0x14]      ; a3 (push esi shifts all)
                   mov eax,[esp+8]         ; pt.x
                   je 0x47AE8B
    zoom arm       shl eax,2               ; 4 * pt.x
                   cdq / and edx,0x1F / add / sar 5   ; / 32 (signed)
                   cdq / idiv [esi+0x18]   ; / m_ptButtonSize.x
    plain arm      idiv [esi+0x18]
    store + y      [ecx] = sq.x (ecx = sq& at [esp+0x10])
                   ... same for pt.y / [esi+0x1C] ...
    clamp x        mov eax,[ecx] / test / jge 0x47AEAE
                   [ecx] = 0               ; sq.x < 0 -> 0
                   cmp eax,[esi+8] (m_ptCellSize.x) / jl 0x47AEB8
                   [ecx] = [esi+8]-1       ; sq.x >= cell -> cell-1
    clamp y        same against [esi+0xC] (m_ptCellSize.y), +4 slot
                   pop esi / ret 0x10

Ours (src/CGameAreaNotes.cpp GetGridSquare, `// 0x47AE30`) is the same
shape: UTIL_ASSERT(m_bInitialized) (__LINE__ 381 = 0x17D, matching the
exe's push 0x17D at 0x47AE46), the a3 zoom arm `4 * pt.x / 32 /
m_ptButtonSize.x` (same signed-div-by-32 order the compiler emitted),
the plain arm, and the negative / >= cell clamps per axis.  Every
ours-side offset was read live from the build PDB and equals the exe
literal: m_bInitialized 4, m_ptCellSize 8 (x +8, y +0xC), m_ptButtonSize
24 = 0x18 (x +0x18, y +0x1C).  No fix was needed.

Fixture: pure over the planted blob -- the only call in the exe body is
the UtilAssert, stubbed as the c47bad0 noreturn pair (four args masked;
the assert set terminates both sides with the same name).  this is a
0x40 CGameAreaNotes blob (vptr normalized, m_bInitialized planted);
`pt` arrives BY VALUE as two 'val' arg cells (ptx, pty -- the exe's
[esp+8]/[esp+0xC] and ret 0x10 = 16 stack bytes), `sq` is a 'ref' cell
(c4052d0 plumbing: the harness pushes the cell's address) whose 8-byte
blob is pre-planted with a sentinel so every set proves both halves are
fully overwritten, and `a3` is a 'val' cell.  Cell/button sizes are
small distinct nonzero values so idiv is well-defined and clamps are
reachable.

Sets: zoom-clean (a3=1, no clamp), zoom-negative (a3=1, negative pts ->
truncating idiv + zero clamps), plain-clean (a3=0), plain-x-over,
plain-y-over, plain-x-boundary (pt.x lands exactly on m_ptCellSize.x ->
jl false -> cell-1), plain-both-negative (both clamps write 0), and the
assert arm (m_bInitialized 0).  Undriven, by design: division by zero
(m_ptButtonSize == 0 faults both sides identically -- UB input).

Precedents: c47bb40 (CGameAreaNotes blob + PDB seams + pure-body case),
c47bad0/c4808a0 (UtilAssert noreturn termination pair), c4052d0 ('val'
arg cells; 'ref' pushes the address).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAreaNotes::GetGridSquare',
    'short': 'CGameAreaNotes::GetGridSquare',
    'exe': 0x47AE30,
    'ours': ('map', '?GetGridSquare@CGameAreaNotes@@QAEXVCPoint@@AAV2@H@Z'),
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
    'returns': 'void',
}

SETS = {
    # 'pt': (x, y) input point, 'a3': zoom flag, 'init': m_bInitialized.
    # Cell size (10, 8), button size (16, 12) for every set.
    'zoom-clean':    {'pt': (1000, 2000), 'a3': 1, 'init': 1},
    'zoom-negative': {'pt': (-100, -70), 'a3': 1, 'init': 1},
    'plain-clean':   {'pt': (333, 444), 'a3': 0, 'init': 1},
    'plain-x-over':  {'pt': (3201, 100), 'a3': 0, 'init': 1},
    'plain-y-over':  {'pt': (100, 1000), 'a3': 0, 'init': 1},
    'plain-x-bound': {'pt': (160, 100), 'a3': 0, 'init': 1},
    'plain-neg':     {'pt': (-1, -1), 'a3': 0, 'init': 1},
    'assert':        {'pt': (5, 5), 'a3': 0, 'init': 0},
}

# exe CGameAreaNotes (listing): m_bInitialized +0x4; m_ptCellSize at
# +0x8 (x +0x8, y +0xC); m_ptButtonSize at +0x18 (x +0x18, y +0x1C).
# Ours resolves all three live from the build PDB (values verified
# equal to the exe literals).
EXE_INIT = 0x4
EXE_CELL = 0x8
EXE_BTN = 0x18
CELL = (10, 8)
BTN = (16, 12)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    ptx = blk_alloc(4)
    pty = blk_alloc(4)
    sq = blk_alloc(8)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('ptx', ptx, 4, 'val'), ('pty', pty, 4, 'val'),
                 ('sq', sq, 4, 'ref'), ('a3', a3, 4, 'val')])

    # Per-image layout seams: exe frozen (listing), ours live from the
    # build PDB (c47bb40 precedent).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oc = layout.our_offsets(pdb, 'CGameAreaNotes')
        init = oc['m_bInitialized'][0]
        cell = oc['m_ptCellSize'][0]
        btn = oc['m_ptButtonSize'][0]
    else:
        init, cell, btn = EXE_INIT, EXE_CELL, EXE_BTN

    m.uc.mem_write(this + init, struct.pack('<I', inp['init']))
    m.uc.mem_write(this + cell, struct.pack('<ii', *CELL))
    m.uc.mem_write(this + btn, struct.pack('<ii', *BTN))
    m.uc.mem_write(ptx, struct.pack('<i', inp['pt'][0]))
    m.uc.mem_write(pty, struct.pack('<i', inp['pt'][1]))
    m.uc.mem_write(a3, struct.pack('<i', inp['a3']))
    # Sentinel: both halves must be fully overwritten by every run.
    m.uc.mem_write(sq, struct.pack('<ii', -559038737, -559038737))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})

    return m
