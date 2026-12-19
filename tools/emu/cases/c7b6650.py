"""0x7B6650 CTlkFileOverrideText::GetString vs ours.

exe decode (0x7B6650, thiscall `ret 8`, args nOffset @ [ebp+8], sString&
@ [ebp+0xc], void, SEH frame): the entry ctor and sTemp ctor are
inlined -- 0x7B666E-0x7B667E load the image's empty-string static
0x8c1758 into sTemp @ [ebp-0x14]; the entry @ [ebp-0x228] is zeroed
([+0]=0, [+4]=-1, m_text rep stosd, [+0x208]=-1).
- Loop head 0x7B66A8: `cmp ebx,-1; je 0x7b6738` (ebx = nOffset).
- 0x7B66B8 saves prev := ebx into the [ebp+8] arg slot; 0x7B66BF
  Seek(nOffset, begin) via vcall [vptr+0x28]; 0x7B66D9 Read(&entry,
  0x20c) via vcall [vptr+0x34]; 0x7B66E9 nOffset := entry.m_nNextOffset
  ([entry+0x208] -> ebx); buffer @ [ebp-0x42c] is zeroed (513 bytes)
  and 0x7B6706 rep movsd copies entry.m_text into it.
- 0x7B6708-0x7B670C sTemp += buffer (call 0x7fcfaa).
- 0x7B6711 THE SELF-REFERENCE GUARD: `cmp [ebp+8], ebx; je 0x7b6738` --
  if the just-read offset equals the entry's next offset the chain
  points at itself and the walk stops AFTER one append.
- Tail 0x7b6738+: lea eax,&sTemp; push eax; call 0x781520; add esp,4 --
  NOT thiscall: 0x781520 is a cdecl void TrimRight(CString*) helper
  (body reads m_pchData/nDataLength from the CString* at [esp+0x20]
  and scans trailing whitespace), then sString = sTemp
  (operator= 0x7fcd07, this = sString), ~CString (0x7fcc1a), ret 8.
ours (0x7e5a50, map 0001:003e4a50; src/CTlkFileOverride.cpp 158-186)
walks the same chain through ours' own CFile vtable slots (Read +0x08,
Seek +0x10) with the buffer copy inlined (rep movsd 0x7e5af1) and the
same tail order (TrimRight ILT 0x410177 -> 0x901cb0 @0x7e5b0d,
operator= ILT 0x40ac63 -> 0x9007e0 @0x7e5b1f, ~CString ILT 0x420266 ->
0x9007d0 @0x7e5b2a, ret 8 0x7e5b4a), but the clean RelWithDebInfo build
CALLS the CString default ctor (ILT 0x416176 -> 0x9007a0 @0x7e5a8f,
inline_ok stub) and the outlined entry ctor (ILT 0x4038b4 -> 0x7e5100
@0x7e5aa1, whose m_text zero-fill is the imported memset through the
0xbc9269 IAT thunk -- 'fill' stub per c7b6500).  The loop guard at
0x7e5aff is ONLY `!= -1`: a self-referencing chain looped forever
(2M-instruction cap) where the exe exits after one append -- fixed in
src/CTlkFileOverride.cpp with the `nPrevOffset == nOffset` break.

Fixture: fake vtable per side at this+0 routing each side's Seek/Read
slots to ONE shared hook per method (c7b6500 pattern); chain content
arrives through the read_buf stub script (one 0x20C blob per hop, the
m_nNextOffset link at entry+0x208 asserted against ours' live layout).
sTemp is a case-owned CStringData blob (nRefs -1 locked, spare
nAllocLength) shared by both sides: the exe's inlined ctor is fed by
overwriting image dword 0x8c1758 (exe literal; the init_cstr docstring
in machine.py cites this exact static) and ours' ctor is the
init_cstr stub pointed at the same buffer -- so the append_str +=
stub's per-byte writes land at identical addresses on both sides.
operator= is the stock assign_ecx action (reads sTemp.m_pchData, stores
it through ECX into the sString fixture cell) on both sides; TrimRight
and ~CString are record-only no-ops (the fixtures carry no trailing
whitespace and the blob is never freed).  The observables are the
Seek/Read call vectors with real offsets, the per-byte append writes,
and the final operator= store.

NOTE on 0x7B6711: before the fix ours' loop re-read entry offset
0x230 forever in the self-loop set; the exe breaks after ONE append.
"""

import struct as _s

_CASE = {
    'name': 'CTlkFileOverrideText::GetString',
    'short': 'TlkFileOverrideText::GetString',
    'exe': 0x7B6650,
    'ours': ('map', '?GetString@CTlkFileOverrideText@@QAEXIAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverrideText',
    'this_size': 0x16,
    'members': ('m_nNextFreeOffset', 'm_bOpen'),
    'field_mapped': False,
    'returns': 'void',
    # exe-side CString callees (listing literals) + ours via the build map;
    # memset_ours is the outlined entry ctor's imported zero-fill
    # (`jmp *[.idata slot]` thunk at 0xbc9269; c42adf0 idiom).
    'extra': {
        'append_orig': 0x7fcfaa,  # CString::operator+=(LPCTSTR), 0x7B670C
        'append_ours': ('map', '??YCString@@QAEAAV0@PBD@Z'),
        'trim_orig': 0x781520,    # CString::TrimRight(), 0x7b6738 tail
        'trim_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'assign_orig': 0x7fcd07,  # CString::operator=(const CString&), tail
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7fcc1a,    # CString::~CString(), tail
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),  # exe inlines (0x8c1758)
        'memset_ours': ('import', 'memset'),
    },
}

CASE = _CASE

# shared hook literals (c7b6500 pattern) + exe image literals
H_SEEK = 0x200
H_READ = 0x210
ENTRY_SIZE = 0x20C      # exe push 0x20c (0x7B66E1)
ENTRY_NEXT_OFF = 0x208  # entry.m_nNextOffset: 0x7B66E9 reads [entry+0x208]
EXE_EMPTY_STR = 0x8c1758  # exe inlined sTemp ctor loads it (0x7B666E)


def _entry(nxt, text=b''):
    b = bytearray(ENTRY_SIZE)
    b[8:8 + 512] = text.encode('latin-1').ljust(512, b'\0')
    b[ENTRY_NEXT_OFF:ENTRY_NEXT_OFF + 4] = _s.pack('<I', nxt & 0xFFFFFFFF)
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    import layout
    eo = layout.nested_offset(ctx['pdb'], 'CTlkFileOverrideTextEntry',
                              ('m_nNextOffset',))
    assert eo == ENTRY_NEXT_OFF, (
        f'stale entry layout: ours m_nNextOffset {hex(eo)} != exe '
        f'{hex(ENTRY_NEXT_OFF)}')
    # deterministic per-side allocation order -> identical blob addresses
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argb = blk_alloc(4)
    sstrobj = blk_alloc(4)
    fvt = blk_alloc(0x40)
    sbase = blk_alloc(0x80)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                (('nOffset', argb, 4, 'val'), ('sString', sstrobj, 4, 'ref')))
    m.uc.mem_write(argb, _s.pack('<I', inp['nOffset'] & 0xFFFFFFFF))
    # sTemp: case-owned CStringData blob (nRefs -1, len 0, spare 0x40)
    sbuf = sbase + 12
    m.uc.mem_write(sbase, _s.pack('<iii', -1, 0, 0x40))
    m.uc.mem_write(sbuf, b'\0')
    if side == 'orig':
        # feed the exe's INLINED sTemp ctor (0x7B666E mov eax,[0x8c1758];
        # 0x7B667E mov [ebp-0x14],eax) -- own-image VA, exe literal
        m.uc.mem_write(EXE_EMPTY_STR, _s.pack('<I', sbuf))
    else:
        m.add_stub({'name': 'CString::CString', 'kind': 'func',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'init_cstr',
                    'val': sbuf, 'inline_ok': True})
    # each side routes ITS OWN slots to the shared hooks (exe CFile Seek
    # +0x28 / Read +0x34; ours +0x10 / +0x08 -- frozen-ABI difference)
    slots = {'orig': (0x28, 0x34), 'ours': (0x10, 0x08)}[side]
    m.uc.mem_write(this, _s.pack('<I', fvt))
    m.uc.mem_write(fvt + slots[0], _s.pack('<I', STUB_PAGE + H_SEEK))
    m.uc.mem_write(fvt + slots[1], _s.pack('<I', STUB_PAGE + H_READ))
    m.add_stub({'name': 'CFile::Seek', 'kind': 'func',
                'addr': STUB_PAGE + H_SEEK, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # script = one 0x20C entry blob per chain hop (m_text then m_nNextOffset)
    script = [_entry(nxt, txt) for txt, nxt in inp['chain']]
    m.add_stub({'name': 'CFile::Read', 'kind': 'func',
                'addr': STUB_PAGE + H_READ, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'read_buf',
                'script': list(script), 'default': {'ret': 1}})
    # sTemp += buffer: stock CString += primitive on the shared blob
    m.add_stub({'name': 'CString::operator+=', 'kind': 'func',
                'addr': addrs['append_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_str',
                'default': {'ret': 0}})
    # TrimRight: fixtures carry no trailing whitespace -> record-only
    # no-op on both.  The CONVENTIONS differ (exe 0x7B6738-0x7B6741 pushes
    # &sTemp and cleans it up itself: cdecl void TrimRight(CString*),
    # body reads m_pchData/[ptr-8] at [esp+0x20]; ours ?TrimRight@...@@QAEXXZ
    # is thiscall, ecx=&sTemp, no push) -- mirror each side's real shape
    # so both records are [&sTemp] = STACK*.
    if side == 'orig':
        m.add_stub({'name': 'CString::TrimRight', 'kind': 'func',
                    'addr': addrs['trim_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CString::TrimRight', 'kind': 'func',
                    'addr': addrs['trim_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # sString = sTemp: stock store of sTemp.m_pchData through ECX
    m.add_stub({'name': 'CString::operator=', 'kind': 'func',
                'addr': addrs['assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'func',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        # the outlined entry ctor's memset(&entry.m_text, 0, 0x200): exe
        # zero-fills inline (rep stosd), so this stub is single-side and
        # must be inline_ok; 'fill' is the stock memset(dst,val,n) action.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m


SETS = {
    # nOffset = -1 -> no hops; TrimRight/operator=/dtor still run
    'empty': dict(nOffset=-1, chain=[]),
    # one entry at 0x20C, next = -1 -> "Goblin", loop exits at the head
    'one-entry': dict(nOffset=0x20C, chain=[('Goblin', -1)]),
    # chain 0x20C -> 0x43C -> end -> "Goblins"
    'two-entries': dict(nOffset=0x20C,
                        chain=[('Goblin', 0x43C), ('s', -1)]),
    # SELF-REFERENCE: entry 0x230's next is 0x230 -- exe 0x7B6711 stops
    # after ONE "Loop" append; ours pre-fix looped to the icount cap
    'self-loop': dict(nOffset=0x230, chain=[('Loop', 0x230)]),
}
