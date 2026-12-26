"""0x78B940 CDimmKeyTable::RescanEverything() — chitin.key parse + rescan.

exe 0x78b940 (165 instrs): SEH frame, this=edi. (1) clear loop: for
m_nEntries ([edi+0xc]) entries at m_pEntries ([edi+0x10], stride 0x18)
store 0 to bUpdated ([eax+0x14]). (2) CFile keyFile local; g_pChitin
([0x8cf6d8]) vcall [edx+0xa4] = CChitin::GetKeyFileName (0 stack args —
the two ebx pushed before it belong to the following Open), Open(name,
modeRead=0, NULL) 0x7fd69c; 0 -> FALSE teardown. (3) Read(&hdr, 0x18)
0x7fd7b9, inline gates: hdr+0 == "KEY " (0x2059454b), hdr+4 == "V1  ";
nResFiles (hdr+8) or nKeys (hdr+0xc) nonzero `ja` 0x78ba2c (the Seek
block), both-zero falls through to the FALSE teardown 0x78b9fa.
(4) Seek(nOffsetToKeyTable hdr+0x14, begin=0) 0x7fd83e — ret 8; the
preceding `push esi` 0x78ba30 is a REGISTER SAVE (epilogue 0x78bb48
pops it), not an argument.
(5) key loop, esi vs hdr+0x0c (nKeys — 0x78ba3c load, 0x78ba84 reread):
Read(&keyEntry, 0xe) (KEYFILE_KEYENTRY
pack(2): resRef 8 + nType @8 + nID @10), temp CResRef built by exe call
0x78ac50 (operator=(BYTE*), VC6 folded the ctor: copy 8, upcase,
zero-fill), AddKey(temp dw0, temp dw1, dword@keyEntry+8, dword@+10)
0x78aef0 pop 16. (6) dir loop: g_pChitin+0x542 (embedded cDimm — THE
layout witness) -> GetElementInDirectoryList(n, &v1) 0x786290, `cmp
eax,1` gates; body builds sDirName, re-calls it (n, &sDirName), and on
==1 calls RescanDirectoryNumberAndName(n, &sDirName) 0x78b780. (7)
success: [edi]=1 (m_bInitialized@0), Close 0x7fd8b7,
RemoveNonUpdatedEntries 0x78b6f0, return 1.

ours (src/CDimmKeyTable.cpp @0x78B940) map
?RescanEverything@CDimmKeyTable@@QAEHXZ: same shape — clear loop,
Open(GetKeyFileName(), CFile::modeRead=0), inlined memcmp header gates
(no CRT call — verified in the ours objdump), Seek(begin), key loop
AddKey(CResRef(keyEntry.resRef), ...), the same double
GetElementInDirectoryList dir loop (FIXME @397 is style-only: ours
declares sDirName in-loop like exe; 1-iteration fixtures make it
inert), m_bInitialized = TRUE, Close, RemoveNonUpdatedEntries, TRUE.
ours routes CFile/CDimmKeyTable calls through ILT thunks to the same
real symbols the stubs target, and issues the GetKeyFileName call as a
`call *0xa4(%eax)` vcall — the stub traps on the PC either way.

Shape divergences absorbed with ours-only inline_ok stubs: exe builds
v1/sDirName from afxEmptyString INLINE (no ctor call) while ours calls
??0CString@@QAE@XZ, and exe folds the loop temp into operator= while
ours calls ??0CResRef@@QAE@XZ once early. ??0CResRef@@QAE@PAE@Z runs
REAL on ours (row 78A9D0: identical semantics to exe's operator=)
producing the compared AddKey temp, with memcpy/memset IAT stubs
('copy'/'fill' actions mirror the synthetic bytes into the write lane).

Fixture: this = CDimmKeyTable blk, m_nEntries=3, m_pEntries -> a 3x0x18
blk with every bUpdated planted 1 (the clear loop's zeroing stores are
compared writes). g_pChitin -> a fake chitin blk whose vtable blk is
filled entirely with a STUB_PAGE magic registered as the
GetKeyFileName stub — slot 0xa4 is the function's only vcall, so the
fill substitutes for pinning the exe vtable, and the same magic on both
sides makes the returned name token compare. GetKeyFileName returns a
planted "chitin.key" blk (same address both sides), so Open's name arg
compares full-width.

KEY-LOOP BOUND = nKeys (hdr+0x0c), confirmed by frame arithmetic: the
Read-gates anchor the header buffer at [esp+0x3c] = entry-0x24, the
Seek is ret 8 (its `push esi` 0x78ba30 is a register save — the
epilogue 0x78bb48 pops it back), so esp = entry-0x64 in the loop and
0x78ba3c `mov eax,[esp+0x4c]` reads entry-0x18 = hdr+0x0c; 0x78ba42
`cmp eax,ebx` / 0x78ba44 `jbe` exit; the tail re-reads the same cell
at 0x78ba84. Execution confirms the field choice: with 2 planted at
dword 3 and 0x40 at dword 4, orig runs exactly 2 iterations (bound 2).
An earlier fixture modeled exe Seek as pop 12 (counting the register
save as an argument), which sat esp +4 high and misread this same
instruction as hdr+0x10; that misreading was briefly encoded in ours
(eb3e11e07, reverted by f94999039). The fixture keeps dword3=2
distinct from dword4=0x40, so either side bounding the wrong field
shows as a call-count mismatch (pre-fix ours ran 64 iterations).
Real CHITIN.KEY: nKeys=25819 @+0xc, nOffsetToKeyTable=24 @+0x14 —
nKeys is the sane bound.

CFile dtor is STUBBED on both sides: ours' compat ~CFile calls Close()
unconditionally (compat/mfc_file.cpp:50) while the exe's MFC dtor
gates on m_bCloseOnDelete — without the stub every fail path diverges
by one extra CFile::Close on ours. Stubbing hides the dtor internals
symmetrically ([strdtor, CFile::~CFile] teardown both sides); the
explicit success-path Close stays COMPARED (1x per side). The CFile
ctor still runs REAL both sides — its vptr/m_hFile frame writes
already compare identical.
Read is COMPARED with rets_writes: call 1 writes the 6-dword header and
returns 0x18, calls 2-3 write one 14-byte key entry each (r0, r1,
nType|(nID&0xffff)<<16 @+8, nID>>16 @+12 — the pack(2) layout, 2
harmless extra scratch bytes inside the 16 written, identical lanes)
and return 0xe; the compared count lane 0x18/0xe/0/e is the struct-size
witness. AddKey is stubbed (its body is row-adjacent, not this row) and
COMPARED: args 0-1 = the REAL-built temp dwords, arg 2 masked 0xffff
(VC6 pushes dword@+8 whose high word carries nID-low garbage; ours
zero-extends the USHORT), arg 3 = nID full. GetElementInDirectoryList's
receiver is compared FULL-WIDTH: exe `add ecx,0x542` vs ours' embedded
cDimm offset is the layout claim of this row; rets [1,1,0] drive one
Rescan. resRefs "ABCDEFGH"/"IJKLMNOP" are already uppercase, so the
folded upcase path is inert here (row 78A9D0's claim, not this one's).
"""

CASE = {
    'name': 'CDimmKeyTable::RescanEverything',
    'short': 'chitin.key header gates, key-entry AddKey loop, directory rescan loop',
    'exe': 0x78B940,
    'ours': ('map', '?RescanEverything@CDimmKeyTable@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x40,
    'members': (),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'gpc_orig': 0x8CF6D8,       # exe g_pChitin (CChitin*)
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getel_orig': 0x786290,     # CDimm::GetElementInDirectoryList(int,CString&)
        'getel_ours': ('map', '?GetElementInDirectoryList@CDimm@@QAEHHAAVCString@@@Z'),
        'rescan_orig': 0x78B780,    # CDimmKeyTable::RescanDirectoryNumberAndName
        'rescan_ours': ('map', '?RescanDirectoryNumberAndName@CDimmKeyTable@@QAEXHABVCString@@@Z'),
        'addkey_orig': 0x78AEF0,    # CDimmKeyTable::AddKey(CResRef,USHORT,RESID)
        'addkey_ours': ('map', '?AddKey@CDimmKeyTable@@QAEHVCResRef@@GI@Z'),
        'rmnu_orig': 0x78B6F0,      # CDimmKeyTable::RemoveNonUpdatedEntries
        'rmnu_ours': ('map', '?RemoveNonUpdatedEntries@CDimmKeyTable@@QAEXXZ'),
        'open_orig': 0x7FD69C,      # CFile::Open(LPCTSTR,UINT,CFileException*)
        'open_ours': ('map', '?Open@CFile@@UAEHPBDIPAX@Z'),
        'read_orig': 0x7FD7B9,      # CFile::Read(void*,UINT)
        'read_ours': ('map', '?Read@CFile@@UAEIPAXI@Z'),
        'seek_orig': 0x7FD83E,      # CFile::Seek(LONG,UINT)
        'seek_ours': ('map', '?Seek@CFile@@UAEHHI@Z'),
        'close_orig': 0x7FD8B7,     # CFile::Close
        'close_ours': ('map', '?Close@CFile@@UAEXXZ'),
        'dtor_orig': 0x7FD5DF,      # CFile::~CFile (m_bCloseOnDelete-gated)
        'dtor_ours': ('map', '??1CFile@@UAE@XZ'),
        'strdtor_orig': 0x7FCC1A,   # CString::~CString
        'strdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'strctor_ours': ('map', '??0CString@@QAE@XZ'),   # ours-only, inline_ok
        'resctor_ours': ('map', '??0CResRef@@QAE@XZ'),   # ours-only, inline_ok
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
    },
}

# Ours takes the key table lock (field_314); the exe leaves it to the callers.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)

_HDR_OK = [0x2059454B, 0x20203156, 5, 2, 0x40, 0x30]
_E1 = [0x44434241, 0x48474645, 0x56780003, 0x1234]   # "ABCDEFGH", nType 3, nID 0x12345678
_E2 = [0x4D4C4B4A, 0x504F4E4D, 0xF00D0005, 0x0BAD]   # "IJKLMNOP", nType 5, nID 0x0BADF00D


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)         # CDimmKeyTable (extent 0x24)
    entries = blk_alloc(0x60)      # 3 x 0x18 CDimmKeyTableEntry
    chit = blk_alloc(0x800)        # fake CChitin (embedded cDimm at +0x542)
    vtbl = blk_alloc(0x400)        # fake CChitin vtable, filled with the magic
    keyfn = blk_alloc(0x20)        # GetKeyFileName() result buffer

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40, [])

    def W(a, v):
        m.uc.mem_write(a, struct.pack('<I', v))

    # CDimmKeyTable pre-state: 3 entries, all bUpdated=1 for the clear loop
    W(this + 0x0c, 3)                       # m_nEntries
    W(this + 0x10, entries)                 # m_pEntries
    for i in range(3):
        W(entries + 0x18 * i + 0x14, 1)     # bUpdated = TRUE
    # g_pChitin -> fake chitin; every vtable dword = the GetKeyFileName
    # hook magic, so the slot-0xa4 vcall lands on the stub on both sides
    # without pinning the exe vtable address
    gkfn = STUB_PAGE + 0x40
    W(addrs['gpc_' + side], chit)
    W(chit, vtbl)
    for off in range(0, 0x400, 4):
        W(vtbl + off, gkfn)
    m.uc.mem_write(keyfn, b'chitin.key\0')

    m.add_stub({'name': 'CChitin::GetKeyFileName', 'addr': gkfn,
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0xFFFFFFFF],
                'default': {'ret': keyfn}})
    m.add_stub({'name': 'CFile::Open', 'addr': addrs['open_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': inp['open']}})
    m.add_stub({'name': 'CFile::Read', 'addr': addrs['read_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0xFFFFFFFF],
                'rets': [0x18, 0xE, 0xE],
                'rets_writes': [[(0, inp['hdr'])],
                                [(0, inp['entries'][0])],
                                [(0, inp['entries'][1])]],
                'default': {'ret': 0}})
    # exe 0x78ba30-32: push esi is a REGISTER SAVE (epilogue 0x78bb4a pops it);
    # only ebx+ecx are Seek's stack args -> real CFile::Seek(LONG,UINT) = ret 8.
    # Modeling orig as pop 12 eats the saved-esi slot -> epilogue over-pops 4.
    m.add_stub({'name': 'CFile::Seek', 'addr': addrs['seek_' + side],
                'kind': 'code', 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CFile::Close', 'addr': addrs['close_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CFile::~CFile', 'addr': addrs['dtor_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimmKeyTable::AddKey', 'addr': addrs['addkey_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFF, 0xFFFFFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CDimm::GetElementInDirectoryList',
                'addr': addrs['getel_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0],
                'rets': inp['getel'], 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimmKeyTable::RescanDirectoryNumberAndName',
                'addr': addrs['rescan_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CDimmKeyTable::RemoveNonUpdatedEntries',
                'addr': addrs['rmnu_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0xFFFFFFFF], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'addr': addrs['strdtor_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inits v1/sDirName from afxEmptyString inline (no ctor call);
        # ours calls the ctor — drop it from the compared sequence
        m.add_stub({'name': 'CString::CString', 'addr': addrs['strctor_ours'],
                    'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'ret': 'ecx'})
        # ours builds one spare CResRef before the Open; exe folds the loop
        # temp into operator= — drop the extra ctor from the sequence
        m.add_stub({'name': 'CResRef::CResRef', 'addr': addrs['resctor_ours'],
                    'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'ret': 'ecx'})
        # CResRef(BYTE*) runs REAL; these mirror its imports
        m.add_stub({'name': 'memcpy', 'addr': addrs['memcpy_ours'],
                    'kind': 'iat', 'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'inline_ok': True, 'action': 'copy'})
        m.add_stub({'name': 'memset', 'addr': addrs['memset_ours'],
                    'kind': 'iat', 'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'inline_ok': True, 'action': 'fill'})
    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m


import struct

SETS = {
    'set1-ok-2keys': dict(open=1, hdr=_HDR_OK, entries=[_E1, _E2], getel=[1, 1, 0]),
    'set2-openfail': dict(open=0, hdr=_HDR_OK, entries=[_E1, _E2], getel=[1, 1, 0]),
    'set3-badmagic': dict(open=1, hdr=[0x2059454C, 0x20203156, 5, 2, 0x40, 0x30],
                          entries=[_E1, _E2], getel=[1, 1, 0]),
    'set4-emptytables': dict(open=1, hdr=[0x2059454B, 0x20203156, 0, 0, 0x40, 0x30],
                             entries=[_E1, _E2], getel=[1, 1, 0]),
    'set5-nodirs': dict(open=1, hdr=_HDR_OK, entries=[_E1, _E2], getel=[0]),
}
