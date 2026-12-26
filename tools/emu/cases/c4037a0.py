"""0x4037A0 C2DArray::Find(CString&, CPoint&, BOOLEAN) const -> BOOLEAN.

Evidence docs/evidence/4037A0.md.  Exe body 0x4037A0..0x4038d? (ret 0xc):
SEH frame, local CString copy of the by-value sSearchString slot (VC6
constructs the local IN the caller's parameter slot, 0x4037c4), MakeUpper
0x4037d3, then walks x=[0,m_nSizeX): bSearchLabels==TRUE compares
m_pNamesX[x] first; y=[0,m_nSizeY): labels && x==0 compares m_pNamesY[y];
every (x,y) compares m_pArray[x + y*m_nSizeX] -- each compare via in-image
CRT strcmp 0x7E7A54 on the cells' chars.  Hits store CPoint as two dwords:
namesX (x,-1) 0x403895, namesY (-1,y) 0x4038a3, array (x,y) 0x4038c0;
miss returns FALSE 0x40386d; local dtor + `ret 0xc`.

Fixture discipline follows c40a790 (same CString helper family): the exe's
MFC CString internals (COW refcount via InterlockedIncrement IAT
0x847138, pool clones in MakeUpper) are not drivable headlessly, so each
side's REAL helper is stubbed under one shared name with identical call
counts: copy ctor exe 0x7FC98F / ours copy-ctor both reduced to the
assign_ecx shared-pointer store (the exe's real body shares m_pData;
ours deep-copies -- representation drift documented, the local's chars
read identically); MakeUpper exe 0x7FD0F0 / ours MakeUpper are no-ops --
fixture strings are preseeded UPPERCASE and the case-insensitive path is
pinned by the MakeUpper call counts (c40a790 precedent); dtor no-ops.
The compare is stubbed under one name 'CStringCompare': exe cdecl
strcmp(label_chars, local_chars) vs ours thiscall
CString::Compare(this=&label object, psz=local chars); arg_cstr records
the compared bytes and scripted per-set rets drive the identical walk
(the rets list also pins the per-set call count -- a stray compare takes
the default ret=1 and diverges the walk).  Label/cell CString objects
{m_pData@0 -> CStringData} are planted in deterministic blk_alloc order
both sides so every pointer compares.

Exe layout: CResHelper<CResText,1012> base 0x10 bytes, then m_pNamesX
+0x10, m_pNamesY +0x14, m_pArray +0x18, m_default CString +0x1C
(GetDefault 0x403530 `add ecx,0x1c`), m_nSizeX WORD +0x20, m_nSizeY WORD
+0x22; ours offsets come live from the build PDB via ctx['off'].

Sets: namesX hit, namesY hits (first/second), array hits (first cell,
mid, last), labels=0 gate proof (a label-equal needle must NOT hit and
pt stays untouched), full-walk miss, nx==0 early-out, and an
empty-needle-vs-empty-cell compare.  Expected verdict EQUAL on every set.
"""

import struct

CASE = {
    'name': 'C2DArray::Find',
    'short': 'C2DArray::Find(CString&,CPoint&,BOOLEAN)',
    'exe': 0x4037A0,
    'ours': ('map', '?Find@C2DArray@@QBEEAAVCString@@AAVCPoint@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'C2DArray',
    'this_size': 0x28,
    'field_mapped': False,
    'members': ('m_pNamesX', 'm_pNamesY', 'm_pArray',
                'm_nSizeX', 'm_nSizeY'),
    'extra': {
        'ctor_orig': 0x7FC98F,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'upper_orig': 0x7FD0F0,
        'upper_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'strcmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '?Compare@CString@@QBEHPBD@Z'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    # deterministic fixture allocation order both sides -> same addresses
    this = blk_alloc(CASE['this_size'])
    pt = blk_alloc(8)
    sobj = blk_alloc(4)          # caller's sSearchString CString object
    lbl = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('s', sobj, 4, 'ref'), ('pt', pt, 8, 'ref'),
                 ('labels', lbl, 4, 'val')])
    m.set_this(0, b'\xaa' * CASE['this_size'])
    m.uc.mem_write(pt, b'\xaa' * 8)
    m.set_arg('labels', 0, struct.pack('<I', inp['labels']))

    def page(text):
        t = text.encode()
        hdr = blk_alloc(12 + len(t) + 1)
        m.uc.mem_write(hdr, struct.pack('<iii', 1, len(t), len(t)) + t + b'\0')
        return hdr + 12          # CString::m_pData points at the CHARS

    # s's CStringData + the s object the caller passed by value
    sdata = page(inp['s'])
    m.uc.mem_write(sobj, struct.pack('<I', sdata))

    # labels/cells: CString object arrays on fixed STACK-region pages
    # (c40a790 precedent).  Both sides treat m_pNamesX/Y and m_pArray as
    # arrays of 4-byte CString OBJECTS: the exe's inlined Compare pushes the
    # object's m_pData (the chars pointer) while ours' thiscall Compare
    # receives the object address in ECX, so the object slots AND the chars
    # pages live in the stack region where both lanes normalize to 'STACK*'.
    # Which entry was compared stays pinned by the scripted rets walk + call
    # count.
    def objs(names, arr, chars_base):
        for i, s in enumerate(names):
            chars = chars_base + i * 0x40
            m.uc.mem_write(chars - 12, struct.pack('<iii', 0, len(s), len(s)))
            m.uc.mem_write(chars, s.encode() + b'\0' * 4)
            m.uc.mem_write(arr + 4 * i, struct.pack('<I', chars))
        return arr

    xarr = objs(inp['xn'], 0x10060000, 0x10064000)
    yarr = objs(inp['yn'], 0x10061000, 0x10064800)
    carr = objs(inp['cells'], 0x10062000, 0x10065000)
    off = ctx['off'][side]
    m.set_this(off['m_pNamesX'], struct.pack('<I', xarr))
    m.set_this(off['m_pNamesY'], struct.pack('<I', yarr))
    m.set_this(off['m_pArray'], struct.pack('<I', carr))
    m.set_this(off['m_nSizeX'], struct.pack('<h', inp['nx']))
    m.set_this(off['m_nSizeY'], struct.pack('<h', inp['ny']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    # local = sSearchString: both bodies reduce to the shared-pointer
    # store (exe really shares; ours deep-copies -- representation drift,
    # chars read identically since MakeUpper is a no-op stub)
    stub('CString::CString(const CString&)', addrs['ctor_' + side],
         'thiscall', 1, 4, action='assign_ecx', deref=True)
    # no-op identities: fixture strings preseeded uppercase
    stub('CString::MakeUpper', addrs['upper_' + side], 'thiscall', 0, 0)
    stub('CString::~CString', addrs['csdtor_' + side], 'thiscall', 0, 0)
    # compare: exe strcmp(label_chars, local_chars) vs ours
    # Compare(this=&label object, psz=local chars); scripted rets drive
    # the identical walk and pin the per-set call count
    if side == 'orig':
        stub('CStringCompare', addrs['strcmp_orig'], 'cdecl', 2, 0,
             arg_cstr=[False, True], rets=list(inp['cmp_rets']))
    else:
        stub('CStringCompare', addrs['cmp_ours'], 'thiscall', 1, 4,
             arg_cstr=[None, True], rets=list(inp['cmp_rets']))
    return m


def G(nx=2, ny=2, xn=('AXX', 'BYY'), yn=('CZZ', 'DWW'),
      cells=('E00', 'F10', 'G01', 'H11')):
    return dict(nx=nx, ny=ny, xn=xn, yn=yn, cells=cells)


SETS = {
    # namesX hit at x=1: AXX!=BYY=0 -> pt (1,-1); 2 compares
    's01_namesx_hit': {**G(), 's': 'BYY', 'labels': 1, 'cmp_rets': (1, 0)},
    # namesY hit at y=0 (needle UPPERCASE; MakeUpper pinned by call count
    # -- the no-op stub keeps it an identity): 3 compares -> pt (-1,0)
    's02_namesy_hit_upper': {**G(), 's': 'CZZ', 'labels': 1,
                             'cmp_rets': (1, 1, 0)},
    # namesY hit at y=1: CZZ!=DWW=0 -> pt (-1,1); 4 compares
    's03_namesy_hit1': {**G(), 's': 'DWW', 'labels': 1,
                        'cmp_rets': (1, 1, 1, 0)},
    # array hit mid-walk: labels all miss, cell (0,1) G01 -> pt (0,1)
    's04_array_hit': {**G(), 's': 'G01', 'labels': 1,
                      'cmp_rets': (1, 1, 1, 1, 1, 0)},
    # labels=0 gate: needle equals namesX[0] but NO label compares run;
    # all four cells miss -> ret 0, pt untouched (0xaa sentinel)
    's05_labels0_skip': {**G(), 's': 'AXX', 'labels': 0,
                         'cmp_rets': (1, 1, 1, 1)},
    # labels=0 array hit at (1,1) -> pt (1,1); 4 cell compares
    's06_array_hit_nolabel': {**G(), 's': 'H11', 'labels': 0,
                              'cmp_rets': (1, 1, 1, 0)},
    # full walk, no match: 2*(2 labels + 2 cells) = 10 compares, ret 0
    's07_no_match': {**G(), 's': 'ZZZ', 'labels': 1,
                     'cmp_rets': (1,) * 10},
    # m_nSizeX == 0: loop never runs, zero compares, ret 0
    's08_nx_zero': {**G(nx=0, xn=(), cells=()), 's': 'AXX', 'labels': 1,
                    'cmp_rets': ()},
    # first cell (0,0) hit after the four label misses -> pt (0,0)
    's09_first_cell': {**G(), 's': 'E00', 'labels': 1,
                       'cmp_rets': (1, 1, 1, 1, 0)},
    # empty needle vs empty cell (0,0), labels=0: strcmp('','') == 0
    's10_empty_cell': {**G(cells=('', 'F10', 'G01', 'H11')), 's': '',
                       'labels': 0, 'cmp_rets': (0,)},
}
