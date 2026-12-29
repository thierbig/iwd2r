"""0x403550 C2DArray::Find(CString&, CString&, CString&, BOOLEAN) -- label
search over the 2D string grid.

Exe: copies sSearchString into a by-value sString (CString copy ctor
0x7FC98F) + MakeUpper 0x7FD0F0, then walks x in [0, m_nSizeX): namesX[x]
label compare (only when bSearchLabels), inner y in [0, m_nSizeY):
namesY[y] compare (bSearchLabels AND x == 0), then cell
m_pArray[x + y*m_nSizeX] compare; compares go through the cdecl 2-arg
equality helper 0x7E7A54 (0 == match).  Hit arms assign the out
CStrings (operator=(const CString&) 0x7FCD07 after a temp copy+MakeUpper;
operator=(LPCSTR) 0x7FCD57 for the "" arm) and return TRUE; the miss
tail destroys the locals and returns FALSE.

The two out CStrings are plain 4-byte blk cells passed as REF args, so
their 'arg:' regions replay through final_state: each hit arm's
operator=(const CString&) store (the assign_ecx action lands the cell's
m_pchData buffer pointer in sXLabel/sYLabel) is the compared evidence
that the RIGHT arm ran, and an at_end probe records both out cells as a
compared call record.  The "" arm's operator=(LPCSTR) is stubbed
action-less on both sides: the exe would store its own-image empty-rep
pointer and ours ours -- image-lane representation, not behavior -- so
that store is NOT compared; the arm is proven by the call record plus
the sXLabel/sYLabel split.  CString methods are stubbed as paired names
on both sides (real bodies are buffer-mutating engine code): the
equality helper's rets are SCRIPTED per set along the exact walk order,
so a side that walks cells/labels in a different order, skips the
x == 0 gate, or reads the bSearchLabels byte wrong desyncs the script
and the call records.  The ctor/MakeUpper/dtor temps are compiler
traffic -> inline_ok (c428ad0 waiver 1); the two operator= stubs are
recorded (not absorbed) so the hit arms' assignment ORDER is compared.

this plant (exe layout, src/C2DArray.h comments): bLoading@0, pRes@4,
cResRef@8 (8), m_pNamesX@0x10, m_pNamesY@0x14, m_pArray@0x18,
m_default@0x1C, m_nSizeX@0x20 (SHORT), m_nSizeY@0x22 (SHORT).

Sets cover (2x2 grid unless noted): namesX[1] hit (labels TRUE),
namesY[1] hit at x == 0 (the gate), cell[3] hit after both label
passes, bSearchLabels FALSE (labels never compared, cell[2] hit),
full miss (all 8 compares, FALSE, out params untouched), and
0x0 grid (loops dead, zero compares).
"""

import struct

CASE = {
    'name': 'C2DArray::Find(CString&, CString&, CString&, BOOLEAN)',
    'short': 'C2DArray::Find',
    'exe': 0x403550,
    'ours': ('map', '?Find@C2DArray@@QBEEAAVCString@@00E@Z'),
    'convention': 'thiscall',
    'returns': 'u8',
    'this_class': 'C2DArray',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cmp': 0x7E7A54,
        'cmp_ours': ('map', '?Compare@CString@@QBEHPBD@Z'),
        'ctor': 0x7FC98F,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'mu': 0x7FD0F0,
        'mu_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'cto': 0x7FCD07,
        'cto_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctostr': 0x7FCD57,
        'ctostr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    sx, sy = inp['sx'], inp['sy']
    # _build() zero-writes every arg block at construction; plants happen
    # through set_arg / mem_write afterwards.  The out CStrings are REF
    # args so their stores land in compared 'arg:sXLabel'/'arg:sYLabel'
    # regions (final_state replays arg: regions).
    xcell = blk_alloc(4)
    ycell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('s', blk_alloc(4), 4, 'ref'),
                 ('sXLabel', xcell, 4, 'ref'),
                 ('sYLabel', ycell, 4, 'ref'),
                 ('b', blk_alloc(4), 4, 'val')])
    m.set_arg('b', 0, struct.pack('<I', inp['b']))

    # CString cell arrays in the blk arena; each {m_pchData} points at a
    # small per-cell buffer (content never read -- all string ops stubbed;
    # the buffer POINTERS are what the op= stores prove)
    def cstr_cells(n):
        cells = [blk_alloc(4) for _ in range(n)]
        for c in cells:
            buf = blk_alloc(4)
            m.uc.mem_write(c, struct.pack('<I', buf))
        return cells

    nx = cstr_cells(sx)
    ny = cstr_cells(sy)
    grid = cstr_cells(sx * sy)

    m.uc.mem_write(this, b'\0' * CASE['this_size'])
    if sx * sy:
        m.uc.mem_write(this + 0x10, struct.pack('<I', nx[0]))
        m.uc.mem_write(this + 0x14, struct.pack('<I', ny[0]))
        m.uc.mem_write(this + 0x18, struct.pack('<I', grid[0]))
    m.uc.mem_write(this + 0x20, struct.pack('<hh', sx, sy))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # compared arm evidence: both out cells, read after the run
    m.at_end.append(lambda: ['out-cells', [
        int.from_bytes(m.uc.mem_read(xcell, 4), 'little'),
        int.from_bytes(m.uc.mem_read(ycell, 4), 'little')]])

    # the equality helper: exe cdecl 2-arg friend (cell, sString), ours
    # thiscall Compare(LPCSTR) (receiver = cell, arg = sString cell);
    # same name, same rets -- the args are per-image lanes, masked
    cmp_spec = {'name': 'CString::Compare/==', 'kind': 'code',
                'addr': a('cmp'), 'arg_masks': [0, 0], 'rets': inp['seq']}
    if side == 'orig':
        cmp_spec.update(conv='cdecl', nargs=2, pop=0)
    else:
        cmp_spec.update(conv='thiscall', nargs=1, pop=4)
    m.add_stub(cmp_spec)
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'inline_ok': True, 'action':
                'assign_ecx', 'deref': True, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::MakeUpper', 'kind': 'code', 'addr': a('mu'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'default': {'ret': 0}})
    # The two operator= stubs are NOT inline_ok: their ORDER pins the hit
    # arms' assignment order (exe y-hit: sYLabel = temp @0x4036d4 THEN
    # sXLabel = "" @0x4036e2; x-hit/cell-hit sXLabel first) -- an absorbed
    # stub would hide a reordered pair.
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('cto'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action':
                'assign_ecx', 'deref': True, 'ret': 'ecx'})
    # the "" literal is a per-image pointer; store nothing, mask its lane,
    # prove the arm by the call record and the out-cell split instead
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': a('ctostr'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True})
    return m


# walk order for a 2x2 grid, bSearchLabels TRUE:
#   namesX[0], (y0: namesY[0], cell[0]), (y1: namesY[1], cell[2]),
#   namesX[1], (y0: cell[1]), (y1: cell[3])
SETS = {
    # hit arm 1: sXLabel <- namesX[1], sYLabel <- ""
    'labels-x-hit': dict(sx=2, sy=2, b=1, seq=[1, 1, 1, 1, 1, 0]),
    # hit arm 2: namesY[1] at x == 0 (the x gate); sYLabel <- namesY[1]
    'labels-y-hit': dict(sx=2, sy=2, b=1, seq=[1, 1, 1, 0]),
    # hit arm 3: cell[3] at x=1,y=1 after both label passes (no "" store)
    'cell-hit': dict(sx=2, sy=2, b=1, seq=[1] * 7 + [0]),
    # bSearchLabels FALSE: labels never compared, cell[2] hit (x=1,y=0)
    'no-labels': dict(sx=2, sy=2, b=0, seq=[1, 1, 0]),
    # full miss: all 8 compares, FALSE, out params stay planted
    'miss': dict(sx=2, sy=2, b=1, seq=[1] * 8),
    # 0x0 grid: loops dead, zero compares
    'zero-size': dict(sx=0, sy=0, b=1, seq=[]),
}
