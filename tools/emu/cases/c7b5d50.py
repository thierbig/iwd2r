"""0x7B5D50 CTlkFileOverrideHeader::~CTlkFileOverrideHeader() -> void.

Vanilla (0x7B5D50-0x7B5DD9, ret): SEH frame push -1/push 0x845A68/fs:[0]
(0x7B5D50-0x7B5D5E, stack+TIB lanes -- dropped non-strict), vptr 0x85E7E4
stored at [esi] (0x7B5D6D), NULL guard on m_ppEntries +0x12
(0x7B5D73-0x7B5D80, je 0x7B5DBB), per-entry loop bounded by m_nEntryCount
+0x16 (0x7B5D8C-0x7B5DA5) with a per-entry NULL guard (0x7B5D92-0x7B5D94)
and operator delete(entries[k]) -- exe 0x7FC984 cdecl, call at 0x7B5D97 --
then operator delete(m_ppEntries) (0x7B5DAB), m_ppEntries = NULL
(0x7B5DB3), and the base-class call mov ecx,esi; call 0x7FD5DF
(CFile::~CFile; mov ecx,esi at 0x7B5DBB, call at 0x7B5DC5) before the SEH
restore + ret
(0x7B5DCF-0x7B5DD9).
Ours (src/CTlkFileOverride.cpp:202-214, map ??1CTlkFileOverrideHeader@
@UAE@XZ at 0x7e5140): vptr 0xc79b04 (0x7e5147), the same NULL guard
(0x7e5143), the same loop (0x7e5152-0x7e5170, per-entry delete push 0x1c;
push eax; call 0x404b33 -> ??3@YAXPAXI@Z, 0x7e5161-0x7e5169), array delete
push 4 (sizeof ptr); call (0x7e5172-0x7e5177), m_ppEntries = NULL
(0x7e517f), then the base dtor as a TAIL JMP mov ecx,edi; pop edi; jmp
0x41f000 -> ??1CFile@@UAE@XZ (0x7e5187-0x7e518a) -- the exe CALLs the base
dtor inside its own epilogue, ours tail-jumps to it, so both sides record
the base dtor as the LAST kept call.

Fixture: the object is a zeroed 0x2E block; sets seed m_ppEntries +0x12
with a 240-byte bump block whose first two slots hold two 0x1C entry
blocks (rest NULL through m_nEntryCount +0x16 = 60) so both the per-entry
NULL-guard arms and the two real deletes drive.  Stubs: operator delete
KEPT both sides under ONE name (exe 0x7FC984 1-arg cdecl; ours
??3@YAXPAXI@Z is the MSVC-sized 2-arg form -- the extra size is
compile-time sizeof traffic, so ours' stub declares nargs 1 and only the
freed pointer compares, stack balanced by the caller's own add esp,8);
CFile::~CFile KEPT both sides plain (exe 0x7FD5DF, ours ??1CFile@@UAE@XZ)
-- the base dtor's internals (exe __EH_prolog variant + CFile vptr
0x85FADC re-store + m_hFile guard reads) are stubbed out symmetrically so
the call record itself compares.  vptr_norm (exe 0x85E7E4 vs ours
0xc79b04).  thiscall, returns 'void'.
"""

CASE = {
    'name': 'CTlkFileOverrideHeader::~CTlkFileOverrideHeader',
    'short': 'TlkFileOverrideHeader::dtor',
    'exe': 0x7B5D50,
    'ours': ('map', '??1CTlkFileOverrideHeader@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverrideHeader',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'dl_orig': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'dla_ours': ('map', '??_V@YAXPAX@Z'),
        'bdt_orig': 0x7FD5DF,
        'bdt_ours': ('map', '??1CFile@@UAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], ())
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['dl_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    if side == 'ours':
        # the table itself goes through delete[]
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dla_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    m.add_stub({'name': 'CFile::~CFile', 'kind': 'code',
                'addr': addrs['bdt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if inp.get('entries'):
        arr = blk_alloc(240)
        e1 = blk_alloc(0x1C)
        e2 = blk_alloc(0x1C)
        m.uc.mem_write(this + 0x12, struct.pack('<I', arr))
        m.uc.mem_write(this + 0x16, struct.pack('<I', 60))
        m.uc.mem_write(arr, struct.pack('<II', e1, e2))
    elif inp.get('zero-count'):
        arr = blk_alloc(240)
        m.uc.mem_write(this + 0x12, struct.pack('<I', arr))
        # m_nEntryCount stays 0: loop arm skipped, array still deleted
    return m


import struct

SETS = {
    'populated': {'entries': True},
    'zero-count': {'zero-count': True},
    'null-array': {},
}
