"""0x4EC1C0 CtrlAltDelete_DisplayText(CString sText) -- 132 bytes, ret 4.

exe 0x4EC1C0 (docs/evidence/4EC1C0.md): inlined walk `mov eax,[0x8CF6DC]`
(g_pBaldurChitin) + `mov ecx,[eax+0x1C88]` (GetScreenWorld), builds the name
argument as an empty CString from the literal at 0x8C5CF8 (CString::CString
(LPCTSTR) 0x7FCC88 -- its non-resource path IAT-calls strlen, so it must be
stubbed; compiler traffic per the doc's waiver), loads lMarker from the
DWORD at
0x84C960 (-1 at rest), pushes (FALSE, marker, &sText, &nameTemp) and calls
CScreenWorld::DisplayText 0x692460 (thiscall, POSITION (const CString&,
const CString&, LONG, BOOLEAN)); destroys the name temp (0x7FCC1A) and
`ret 4` pops the by-value CString argument.  ours (src/CtrlAltDelete.cpp:30)
is the cdecl sibling: real CBaldurChitin::GetScreenWorld() at its own PDB
member offset, CString("") built by the compat ctor (heap-free), the -1 /
FALSE spelled as literals.

The seam is reconciled per side by planting the screen pointer at each
side's own chitin offset (exe 0x1C88 vs ours m_pEngineWorld) so the callee
stub's `this` compares equal -- that pins ours' walk.  The row's observable
is the forwarded marker/flag pair: the exe reads the marker out of image
data (0x84C960, -1 at rest) while the port spells the -1 literal, and the
stub compares both forward values at full width.

The two CString arguments of DisplayText are `const CString&` -- the pushed
value is the address of the CString OBJECT, so a single deref would read
the pchData pointer bytes, not text (c484730 precedent): those two args are
masked to 0, and the ctor/dtor traffic is stubbed inline_ok on both sides
(not this row's claim).  The case's own by-value CString arg pushes the
pchData of one LOCKED CStringData buffer per side (nRefs=-1 so no real
Release ever frees it).  Text content is drive-only: it never changes a
compared value, the sets just prove reach with distinct buffers.
Returns 'void' -- callee ret and EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_DisplayText',
    'short': 'DisplayText',
    'exe': 0x4EC1C0,
    'ours': '?CtrlAltDelete_DisplayText@@YAXVCString@@@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'dt2_orig': 0x692460,
        'dt2_ours': ('map',
                     '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                     'ABVCString@@0HE@Z'),
        'cstrctor_orig': 0x7FCC88,
        'cstrctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x2000)
    screen = blk_alloc(0x200)
    if side == 'orig':
        screen_load = 0x1C88
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        screen_load = ch['m_pEngineWorld'][0]
    # cdecl takes no this, but Machine zeroes a this block unconditionally
    # (c43d590 precedent): give it a small dummy blob.
    this = blk_alloc(4)
    # LOCKED CStringData header (nRefs=-1) + chars; the arg cell holds the
    # pchData pointer (CString is one pointer wide, by value = m_pchData).
    text = inp['text']
    sbuf = blk_alloc(12 + len(text) + 1)
    pch = sbuf + 12
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4,
                [('sText', pch, 4, 'val')])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, len(text), max(len(text), 4)))
    m.uc.mem_write(pch, text + b'\x00')
    m.set_arg('sText', 0, struct.pack('<I', pch))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen))
    for stub in (
        # the row's claims: which receiver the walk lands on + the forwarded
        # marker/flag pair.  COMPARED (not inline_ok).  The two CString
        # object addresses are masked (const CString& pushed = the object's
        # address; a single deref reads pointer bytes, c484730 precedent).
        {'name': 'CScreenWorld::DisplayText(4)', 'kind': 'code',
         'addr': addrs['dt2_' + side], 'conv': 'thiscall',
         'nargs': 4, 'pop': 16, 'arg_masks': [None, 0, 0, None, None],
         'default': {'ret': 0}},
        # CString ctor/dtor + name-temp traffic: compiler library, not this
        # row's claim (the evidence doc waives it).
        {'name': 'CString::CString', 'kind': 'code',
         'addr': addrs['cstrctor_' + side], 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'default': {'ret': 0}, 'inline_ok': True},
        {'name': 'CString::~CString', 'kind': 'code',
         'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
    ):
        m.add_stub(stub)
    return m


SETS = {
    'set1-empty': dict(text=b''),
    'set2-short': dict(text=b'Hello'),
    'set3-phrase': dict(text=b'Icewind Dale II ctrl-alt-delete text'),
}
