"""0x78CF60 CResCache::GetUnusedSize -- free-disk-space probe with a
GetDiskFreeSpaceExA dynamic fallback.

int CResCache::GetUnusedSize()
thiscall, 0 stack args; returns min(m_nAvailableCacheSize, computed).

exe 0x78CF60 (listing-verified): locals at [esp+0..0x1c] frame F --
free=[F] bytes=[F+4] sectors=[F+8] total=[F+0xc].  0x78cf7e
GetDiskFreeSpaceA(NULL,&sectors,&bytes,&free,&total) through IAT
0x84727c (stdcall, callee pops 0x14).  Success requires eax != 0
0x78cf84 AND free != 0 0x78cf88.  Then 0x78cf90-0x78cfa5 computed =
sectors * (free >> 7) * (bytes >> 3); 0x78cfa8 `cmp esi,0x200000` --
jl 0x78cfb7: v1 = sectors*bytes*free - 0x989680 0x78cfb7-0x78cfbd,
else v1 = 0x7fffffff 0x78cfb0.  0x78cfc2 `mov ecx,[ebp+0x120]`
m_nAvailableCacheSize; 0x78cfca `jge` tail 0x78d07c returns v1 when
avail >= v1, else 0x78cfd0-0x78cfd2 returns avail (the min).
Failure arm 0x78cfd9: LoadLibraryA("kernel32.dll" 0x8b13a0) through
IAT 0x8472b8 (stdcall); NULL -> 0x78d076 return avail.  GetProcAddress
through IAT 0x8472bc TWICE 0x78cffb/0x78d00b
("GetDiskFreeSpaceExA" 0x8b138c): first result normalized to a strict
BOOL via `neg esi; sbb esi,esi; neg esi` 0x78d004-0x78d009, second
result stored to the pfn static [0x8e7514] 0x78d00f.  !have ->
0x78d06f FreeLibrary IAT 0x8472c0, return avail.  Have ->
0x78d01b-0x78d025 ExA(NULL,&availLow,&totalFree,NULL) through
`call eax` (stdcall, callee pops 0x10); eax==0 -> FreeLibrary + avail.
Else FreeLibrary 0x78d02b, then 0x78d032 high dword of availFree != 0
-> 0x78d056 clamp tail (avail, or INT_MAX when avail >= INT_MAX
0x78d05c-0x78d065); else 0x78d03a-0x78d04a unsigned
`(low - 0x989680) > 0x7fffffff` -> same clamp tail, else
0x78d04c v = low - 0x989680 and the shared min tail.

ours 0x6ec420 (disasm-verified, ?GetUnusedSize@CResCache@@QAEHXZ):
identical frame semantics with locals ebp-4..ebp-0x10; the gfds call
goes through ILT 0x413b51 -> ?GetDiskFreeSpaceA@@YAHPBDPAI111@Z
0x8a9010 (our cdecl shim, caller `add esp,0x14` 0x6ec442); free
[ebp-4] 0x6ec449, bytes [ebp-8], sectors [ebp-0xc]; the SAME computed
formula 0x6ec45a-0x6ec463 and 0x200000 threshold 0x6ec466, with both
clamps folded into `cmovge` 0x6ec47d/0x6ec49c (register-only -- same
results as the exe's branches, no stores).  LoadLibraryA shim
0x89e9d0 via 0x40a939 0x6ec4a8 (cdecl, caller add esp,4); GetProcAddress
shim 0x89e670 via 0x41136f TWICE 0x6ec4c0/0x6ec4cd; ours tests the
RAW first return at 0x6ec4da where the exe normalizes -- with stub
returns constrained to 0/1 both sides branch identically; second
return stored to pfn [0xef1b88] ('map' ?pfnGetDiskFreeSpaceExA...)
0x6ec4d5.  ExA through `call eax` 0x6ec4ea with the same 4 pushes and
no caller cleanup (the P6GH stdcall type means the callee pops 16 --
stub pops 16 on both sides so ours' later pop edi/esi/ebx run on a
balanced esp).  FreeLibrary shim 0x89e3c0 via 0x41885e 0x6ec4f1 /
0x6ec538 (cdecl, caller add esp,4).  Clamps 0x6ec4f9-0x6ec52f
high-dword test, unsigned ja, cmovl/cmovge min -- same results.

Fixture: all five externals are inline_ok stubs (their call/arg
records are dropped; the rets_writes out-param writes are what the
bodies consume, and the only fn-visible state effects are the pfn
static store -- per-side addresses 0x8e7514 / 0xef1b88 with the same
planted value -- and this+0x120 reads, never written by this fn).
ExA is a 'code' stub at STUB_PAGE+0x100 on both sides, planted into
the pfn static as the second GetProcAddress return, so `call eax`
lands on it identically.  ours' PDB member offsets asserted against
the exe's [reg+0x120] (m_nAvailableCacheSize) and the header layout.

Sets: 'ok-noclamp' (gfds succeeds, computed < 2M -> v1 negative-free
formula, min picks v1), 'ok-intmax' (computed >= 2M -> v1 INT_MAX,
min picks INT_MAX), 'ok-neg' (v1 goes negative -- signed jge/min),
'fail-ex-ok' (gfds ret 0 -> ExA succeeds low=12345678 high=0 ->
v = low-10M, FreeLibrary on the success path), 'fail-ex-clamp'
(high==0 but unsigned (low-10M) > INT_MAX -> avail clamp tail),
'fail-nogpa' (GetProcAddress returns 0 -> pfn static = 0, FreeLibrary,
return avail), 'fail-nomod' (LoadLibraryA returns NULL -> immediate
avail, no GPA/FreeLibrary).

Precedents: c78a900 (IAT-vs-cdecl shim stub pairs, ours PDB member
offset asserts), c78a7e0 (rets_writes out-param materialization).
"""

import struct
from pathlib import Path

FN_PTR = 0x61000100          # ExA stub body, planted into the pfn static
HMOD = 0x06700000            # fake HMODULE, never dereferenced

CASE = {
    'name': 'CResCache::GetUnusedSize',
    'short': 'CResCache::GetUnusedSize',
    'exe': 0x78CF60,
    'ours': ('map', '?GetUnusedSize@CResCache@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCache',
    'this_size': 0x168,
    'members': ('m_nAvailableCacheSize', 'm_nCacheSize'),
    'field_mapped': False,
    'extra': {
        'gds_orig': 0x84727C,   # GetDiskFreeSpaceA IAT slot
        'gds_ours': ('map', '?GetDiskFreeSpaceA@@YAHPBDPAI111@Z'),
        'll_orig': 0x8472B8,    # LoadLibraryA IAT slot
        'll_ours': ('map', '?LoadLibraryA@@YAPAUHINSTANCE__@@PBD@Z'),
        'gpa_orig': 0x8472BC,   # GetProcAddress IAT slot
        'gpa_ours': ('map',
                     '?GetProcAddress@@YAP6GHXZPAUHINSTANCE__@@PBD@Z'),
        'fl_orig': 0x8472C0,    # FreeLibrary IAT slot
        'fl_ours': ('map', '?FreeLibrary@@YAHPAUHINSTANCE__@@@Z'),
        # ExA body sits at FN_PTR (module const, identical both sides);
        # the stub is declared with that literal in build() -- extras
        # reject ours-side literals.
    },
    'returns': 'u32',
}

# ok: GetDiskFreeSpaceA succeeds (rets_writes fill sectors/bytes/free/
# total).  sec/byt/fre feed computed = sec*(fre>>7)*(byt>>3).
# avail = m_nAvailableCacheSize (this+0x120).
SETS = {
    'ok-noclamp': dict(ok=1, sec=64, byt=512, fre=1000, tot=777,
                       avail=50000000, exa=0),
    'ok-intmax': dict(ok=1, sec=4096, byt=512, fre=0x20000, tot=1,
                      avail=0x7FFFFFFF, exa=0),
    'ok-neg': dict(ok=1, sec=1, byt=8, fre=128, tot=1,
                   avail=50000000, exa=0),
    'fail-ex-ok': dict(ok=0, avail=50000000, exa=1,
                       low=12345678, high=0),  # lint: ok low-cache-size value, not an address
    'fail-ex-clamp': dict(ok=0, avail=50000000, exa=1,
                          low=0xFFFFFFFF, high=0),
    'fail-nogpa': dict(ok=0, avail=50000000, exa=0, gpa=0),
    'fail-nomod': dict(ok=0, avail=50000000, exa=0, nomod=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    if side == 'ours':
        import layout
        oc = layout.our_offsets(pdb, 'CResCache')
        assert oc['m_nAvailableCacheSize'][0] == 0x120, oc
        assert oc['m_nCacheSize'][0] == 0x11C, oc

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    m.uc.mem_write(this + 0x120, pack('<I', inp['avail'] & 0xFFFFFFFF))

    def stub(name, addr, spec):
        d = {'name': name}
        d.update(spec)
        d['addr'] = addr
        m.add_stub(d)

    if side == 'orig':
        conv, pop = 'stdcall', lambda n: 4 * n
        kind = 'iat'
    else:
        conv, pop = 'cdecl', lambda n: 0
        kind = 'code'

    # --- GetDiskFreeSpaceA(NULL, &sectors, &bytes, &free, &total) -----
    gds = {'kind': kind, 'conv': conv, 'nargs': 5, 'pop': pop(5),
           'inline_ok': True, 'default': {'ret': 1}}
    if inp['ok']:
        gds['rets_writes'] = [[(1, [inp['sec']]), (2, [inp['byt']]),
                               (3, [inp['fre']]), (4, [inp['tot']])]]
    else:
        gds['default'] = {'ret': 0}
    stub('GetDiskFreeSpaceA', a('gds'), gds)

    # --- LoadLibraryA("kernel32.dll") ----------------------------------
    ll = {'kind': kind, 'conv': conv, 'nargs': 1, 'pop': pop(1),
          'inline_ok': True,
          'default': {'ret': 0 if inp.get('nomod') else HMOD}}
    stub('LoadLibraryA', a('ll'), ll)

    # --- GetProcAddress x2: (BOOL-ish have, fn pointer) ----------------
    have = 0 if inp.get('gpa') == 0 else 1
    stub('GetProcAddress', a('gpa'),
         {'kind': kind, 'conv': conv, 'nargs': 2, 'pop': pop(2),
          'inline_ok': True, 'rets': [have, FN_PTR]})

    # --- FreeLibrary(hmod) ----------------------------------------------
    stub('FreeLibrary', a('fl'),
         {'kind': kind, 'conv': conv, 'nargs': 1, 'pop': pop(1),
          'inline_ok': True, 'default': {'ret': 1}})

    # --- GetDiskFreeSpaceExA via `call eax` (planted pfn) ---------------
    if inp['exa']:
        stub('GetDiskFreeSpaceExA', FN_PTR,
             {'kind': 'code', 'conv': 'stdcall', 'nargs': 4, 'pop': 16,
              'inline_ok': True, 'ret': inp['exa'],
              'rets_writes': [[(1, [inp['low'], inp['high']]),
                               (2, [0, 0])]]})

    return m
