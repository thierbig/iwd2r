"""0x7C34D0 CImm::sub_7C34D0(this) -> CString (copy of field_134).

Evidence docs/evidence/7C34D0.md (built here); survey task-224 row 2.
Clone of c7c34a0 (row 1, same shape): exe body 0x7C34D0..0x7C34F3 (ret 4)
is byte-for-byte the row-1 getter with the member offset changed -- it
takes the hidden sret off [esp+0xc], computes this+0x134 (&field_134 per
CImm.h), pushes it, moves sret into ECX and calls the MFC CString copy
constructor (CString_Construct 0x7FC98F), then returns eax = sret.

Ours (src/CImm.cpp sub_7C34D0) is `return field_134;` and compiles to the
same shape: hidden sret stack arg 0, one call to the compat CString copy
ctor ??0CString@@QAE@ABV0@@Z (may be inlined by the build; inline_ok
absorbs that asymmetry).

The copy ctor is stubbed on both sides with the same name and the
'assign_ecx' primitive: read the 4-byte m_pData word at the pushed &src
and store it through ECX (sret).  That compares the call stream itself --
stub ecx == sret (same deterministic block both sides), stub arg ==
this+field_134 (proves the member offset; ours offset resolved live from
the PDB via field_mapped), plus eax == sret.  The source CString is
planted in the this block (m_pData -> a fixture CStringData page), so the
planted pointer also lands in the final-state compare.

Sets cover a short string, VC6 empty string (m_pData == NULL), a 15-char
boundary string and a long string.  Expected verdict EQUAL on every set.
"""

import struct

CASE = {
    'name': 'CImm::sub_7C34D0',
    'short': 'CImm::sub_7C34D0',
    'exe': 0x7C34D0,
    'ours': ('map', '?sub_7C34D0@CImm@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CImm',
    'this_size': 0x140,
    'members': ('field_134',),
    'field_mapped': True,
    'extra': {
        'cctor_orig': 0x7FC98F,
        'cctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
    'returns': 'ptr',
}

# fixture CStringData page: header at page-12, chars at page
PAGE = 0x10060000


def _page(m, addr, text):
    b = text.encode('latin-1')
    m.uc.mem_write(addr - 12, struct.pack('<iii', -1, len(b), len(b)))
    m.uc.mem_write(addr, b + b'\0' * 4)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    sret = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sret', sret, 4, 'ref')])

    off = ctx['off'][side]['field_134']
    ptr = 0 if inp['text'] is None else PAGE
    if ptr:
        _page(m, PAGE, inp['text'])
    m.uc.mem_write(this + off, struct.pack('<I', ptr))

    # CString::CString(const CString&): ecx = dest (sret), arg = &src
    m.add_stub({'name': 'CString::CString(const CString&)',
                'kind': 'code',
                'addr': addrs['cctor_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'deref': True,
                'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    's01-short': dict(text='Auril'),
    's02-empty-null': dict(text=None),
    's03-b15': dict(text='Malchor Harpell'),
    's04-long': dict(text='Malchor Harpell, the Seven Sisters and the '
                          'Harpers of the North hold '),
}
