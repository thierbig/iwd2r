"""0x43B4C0 CBaldurMessage::GetDeleteAreaString() -- copy the poll string.

exe (0x43B4C0): sret -- the hidden return buffer is the first pushed arg
([esp+0xc] after push ecx/push esi).  The body is `add ecx, 0x74` (the
m_sDeleteAreaString member), push it, ecx = retbuf, call the CString copy
ctor 0x7FC98F, return the retbuf in eax (`ret 4`).  ours
(?GetDeleteAreaString@CBaldurMessage@@QAE?AVCString@@XZ) is
`return m_sDeleteAreaString;` and MSVC lowers it to the same sret shape.

Callees:
  CString::CString(const CString&) -- STUBBED both sides (exe 0x7FC98F /
    ours ??0CString@@QAE@ABV0@@Z) returning the source m_pchData pointer.
    The two bodies diverge by compat design on the buffer internals: the
    exe shares the buffer (dest[0] = src.pch + InterlockedIncrement on
    nRefs at pch-0xC, import 0x847138) while ours' copy ctor deep-copies
    through ?Assign@CString@@AAEXPBDH@Z (0x8fcb40 alloc + 0xbc40e5
    memcpy + release -- a fresh allocation, no refcount write).  Same
    observable string content, different heap internals, so the ctor is
    stubbed to the shared contract (ret = src pch, eax) exactly as the
    c42adf0 family stubs the exe CString shapes; the destination-buffer
    write stays inside the stub, and the case pins everything
    GetDeleteAreaString itself does: member offset 0x74, one pushed arg,
    retbuf pointer returned in eax.

Layout: this seeded through ctx['off'][side] -- m_sDeleteAreaString
annotated at 0x0074 in src/CMessage.h (this_size 0x78 keeps the 4-byte
CString member inside the compared region).  The member points at a
preseeded CStringData blob ({header dwords, chars}); sets vary the
content/length and the header shape (normal refcount 2, empty string,
locked/negative refcount the exe ctor's jl arm would test before its
stub boundary).
"""

import struct

CASE = {
    'name': 'CBaldurMessage::GetDeleteAreaString',
    'short': 'GetDeleteAreaString',
    'exe': 0x43B4C0,
    'ours': ('map', '?GetDeleteAreaString@CBaldurMessage@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x78,           # m_sDeleteAreaString annotated at 0x0074
    'members': ('m_sDeleteAreaString',),
    'field_mapped': False,
    'extra': {
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rb = blk_alloc(4)            # sret return buffer (CString = 4 bytes)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('retbuf', rb, 4, 'ref')])

    # CStringData blob: three header dwords then the chars.  -0x8 holds a
    # refcount the exe ctor would touch and -0x4 the length ours'
    # Assign-style paths read; both stay untouched under the stub.
    text = inp['text'].encode() + b'\x00'
    hdr = struct.pack('<iii', inp.get('alloc', len(inp['text']) + 1),
                      inp.get('refs', 2), len(inp['text']))
    blob = m.preseed_heap(12 + len(text), hdr + text, 0)
    m.set_this(off['m_sDeleteAreaString'], struct.pack('<I', blob))

    m.add_stub({'name': 'CString::CString(const CString&)',
                'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': blob}})
    return m


SETS = {
    # Non-empty poll string, normal refcount: stub returns the blob
    # pointer in eax on both sides, retbuf untouched.
    'copy-nonempty': dict(text='Delete Area?'),
    # Empty string (length 0 header): same pass-through, no content.
    'copy-empty': dict(text=''),
    # Negative (locked) refcount: the exe ctor's jl 0x7fc9ac arm tests
    # this field before the stub boundary; both sides still return the
    # same pointer from the stub.
    'copy-locked': dict(text='Area X', refs=-1, alloc=8),
}
