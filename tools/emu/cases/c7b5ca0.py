"""0x7B5CA0 CTlkFileOverrideHeader::CTlkFileOverrideHeader() -> this.

Vanilla (0x7B5CA0-0x7B5D2A, ret 0): SEH frame via __EH_prolog 0x7FD58A
(0x7B5CBD), vptr 0x85E7E4 stored at [esi] (0x7B5CC7), m_header +0x1A
(0x14 bytes, the on-disk CTlkFileOverrideHeaderFileHeader) zeroed as five
dword stores 0x7B5CC2-0x7B5CE5, m_bOpen +0x10 = 0 (0x7B5CE8), m_nEntryCount
+0x16 = 0x3C (60, 0x7B5CEB), operator new 0x7FC95B(0xF0 = 60 * 4 pointer
bytes, pushed at 0x7B5CCD, called 0x7B5CF2) -> m_ppEntries +0x12
(0x7B5CFA), and a zero loop over the 60 entry pointers
(0x7B5D06-0x7B5D17).  Returns eax = this (0x7B5D1D).
Ours (src/CTlkFileOverride.cpp, map ??0CTlkFileOverrideHeader@@QAE@XZ):
memset of m_header, m_bOpen = FALSE, m_nEntryCount = 60, `new
CTlkFileOverrideHeaderEntry *[60]` and the same zero loop.

Fixture: the object is an all-zero 0x2E-byte block (the ctor never reads
`this`).  The exe's SEH frame and ours' MSVC EH/GS registration write only
stack/TIB lanes, which the verdict drops non-strict.  Stub: operator new
KEPT on both sides (exe 0x7FC95B cdecl pop 0; ours ??_U@YAPAXI@Z) with
action 'bump_new' so the 0xF0 allocation returns a fresh zeroed block from
the same bump sequence on both sides and its size/ret lanes compare.
thiscall, returns 'ptr'.
"""

CASE = {
    'name': 'CTlkFileOverrideHeader::CTlkFileOverrideHeader',
    'short': 'TlkFileOverrideHeader::ctor',
    'exe': 0x7B5CA0,
    'ours': ('map', '??0CTlkFileOverrideHeader@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverrideHeader',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??_U@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], ())
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    return m


SETS = {
    'default': {},
}
