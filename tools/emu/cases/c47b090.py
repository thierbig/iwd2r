"""0x47B090 CGameAreaNotes::Add() -- the no-arg wrapper (166 bytes).

    if (!m_bInitialized)                                    ([this+4])
        UtilAssert(550, __FILE__, "m_bInitialized");        (0x780C00, noreturn)
    Add(m_rArea.GetResRefStr(), m_cAreaNote.m_startX,
        m_cAreaNote.m_startY, m_szBuffer,
        sub_47B140() << 16, -1);                            (0x47B330, void)

exe listing 0x47B090-0x47B135: SEH frame; `mov eax,[esi+4]; test/ jne
0x47b0cb` guards UtilAssert(0x226=550, 0x8a8588, 0x8a85bc) at 0x47B0C3
(the call is followed by fall-through 0x47B0CB, but UtilAssert is
noreturn -- c47bad0/c4808a0 precedent); `call 0x47b140` runs REAL on
both sides -- exe body is `mov al,[ecx+0x8D]; ret` (field_8D), ours
?sub_47B140@CGameAreaNotes@@QAEEXZ = `return field_8D` -- so the case
pins ours' field_8D offset through the VALUE: the wrapper's
`and eax,0xff; shl eax,0x10` (0x47B0D4/D9) folds the planted byte into
Add's fifth argument 0x002A0000-style, compared at full width.
m_szBuffer's temp is staged by the CString copy ctor 0x7FC98F and the
area name by CResRef::GetResRefStr 0x78AA30 -- both stubbed inline_ok
(c43a470: C++ leaves argument evaluation order unspecified, and with
ctors stubbed the by-value CString slots stay frame-reuse garbage ->
arg_masks 0).  The tail call is the six-stack-arg Add 0x47B330 thiscall
pop 24 (verified separately, docs/evidence/47B330.md); its scalar args
are compared at declared width: x/y masked 0xFFFF, the CString slots
masked 0, the color and the -1 id at full width.

Comparison surface = the init=0 set terminating at the UtilAssert call
on both sides (noreturn stub, args masked), and on the init=1 sets the
single Add row: correct arity/pop, startX/startY read from the right
per-side m_cAreaNote offsets, sixth arg -1, and fifth arg = planted
field_8D byte << 16 -- which fails unless ours' field_8D sits where the
PDB says AND ours' sub_47B140 promotion masks to BYTE like the exe's
`and eax,0xff`.  Return is void on both sides (eax holds GetResRefStr
leftovers, not compared).

Per-side offsets: exe literals m_bInitialized +4, m_cAreaNote.m_startX
+0x3C, m_startY +0x3E, field_8D +0x8D (m_rArea +0x80 and m_szBuffer
+0x88 feed stub args only, never dereferenced); ours resolves all four
live from the PDB via layout.nested_offset.

Undriven, by design: the bodies of GetResRefStr/copy-ctor/Add
(each has or gets its own verification) and ours' assert-message
content (args masked; the firing itself is the compared fact).
"""

import struct
from pathlib import Path

EXE_INIT = 0x4
EXE_X = 0x3C
EXE_Y = 0x3E
EXE_F8D = 0x8D

CASE = {
    'name': 'CGameAreaNotes::Add',
    'short': 'CGameAreaNotes::Add',
    'exe': 0x47B090,
    'ours': ('map', '?Add@CGameAreaNotes@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'add_orig': 0x47B330,
        'add_ours': ('map', '?Add@CGameAreaNotes@@QAEXVCString@@GG0II@Z'),
        'getresref_orig': 0x78AA30,
        'getresref_ours': ('map', '?GetResRefStr@CResRef@@QBE?AVCString@@XZ'),
        'ctorcopy_orig': 0x7FC98F,
        'ctorcopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
    'returns': 'void',
}

SETS = {
    'normal':  {'init': 1, 'x': 100, 'y': 200, 'f8d': 0x2A},
    'assert':  {'init': 0, 'x': 100, 'y': 200, 'f8d': 0x2A},
    'edge':    {'init': 1, 'x': 0xFFFF, 'y': 0x8000, 'f8d': 0xFF},
    'zero':    {'init': 1, 'x': 0, 'y': 0, 'f8d': 0},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {'init': layout.nested_offset(pdb, 'CGameAreaNotes',
                                            ('m_bInitialized',)),
               'x': layout.nested_offset(pdb, 'CGameAreaNotes',
                                         ('m_cAreaNote', 'm_startX')),
               'y': layout.nested_offset(pdb, 'CGameAreaNotes',
                                         ('m_cAreaNote', 'm_startY')),
               'f8d': layout.nested_offset(pdb, 'CGameAreaNotes',
                                           ('field_8D',))}
    else:
        off = {'init': EXE_INIT, 'x': EXE_X, 'y': EXE_Y, 'f8d': EXE_F8D}
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.set_this(off['init'], b'\x01' if inp['init'] else b'\x00')
    m.set_this(off['x'], struct.pack('<H', inp['x']))
    m.set_this(off['y'], struct.pack('<H', inp['y']))
    m.set_this(off['f8d'], struct.pack('<B', inp['f8d']))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    m.add_stub({'name': 'CGameAreaNotes::Add(6)', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'default': {'ret': 0},
                # arg1/arg4 = by-value CString object slots (uninitialized
                # stub traffic, mask 0, c43a470); x/y at declared WORD
                # width; color and -1 at full width
                'arg_masks': [None, 0, 0xFFFF, 0xFFFF, 0, None, None]})
    m.add_stub({'name': 'CResRef::GetResRefStr', 'kind': 'code',
                'addr': addrs['getresref_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                # this = &m_rArea and arg = the hidden return slot: both
                # stack/this-relative, masked per c43a470
                'arg_masks': [0, 0], 'inline_ok': True})
    # eval order C++-unspecified + slot garbage -- inline_ok both sides
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['ctorcopy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'inline_ok': True})
    return m
