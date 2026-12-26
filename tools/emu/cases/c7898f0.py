"""0x7898F0 CResFile::~CResFile -- the CRes teardown pair: CloseFile if
open, then the embedded CFile member dtor at +0x28.

BOOL-less dtor, thiscall, plain `ret`; complete dtor both sides.

exe 0x7898F0 (listing-verified): SEH frame 0x7898f0-0x789906
(fs:[0] TIB lane dropped); `mov esi,ecx` 0x789907; vtable restore
`mov [esi],0x85dc04` 0x78990d (single store -- the exe's CObject base
has no vptr of its own); `mov eax,[esi+0x24]` 0x789913 m_bOpen;
test/je 0x78991e skips `call 0x78a080` 0x789922 (CResFile::CloseFile);
`lea ecx,[esi+0x28]` 0x789927 + `call 0x7fd5df` 0x78992f -- the
embedded CFile's complete dtor, called directly (non-virtual, m_cFile
live-checked ours-side == 0x28); SEH pop 0x789934-0x789943.

ours 0x6eeb70 (disasm-verified, ??1CResFile@@UAE@XZ): same SEH +
security-cookie push (0xeb3640 read at 0x6eeb82; no check call in the
tail -- clang elided it); `cmp [esi+0x24],0` 0x6eeb95 (m_bOpen at the
IDENTICAL exe offset); vtable store `mov [esi],0xc6a2b0` 0x6eeb99;
`call 0x41e650` 0x6eeba1 (ILT -> CloseFile 0x6eed10); `lea
ecx,[esi+0x28]` + `call 0x41f000` 0x6eeba9 (ILT -> ??1CFile@@UAE@XZ
0x902960); SECOND vtable store `mov [esi],0xc49894` 0x6eebae (ours'
compat CObject carries a vptr where the exe's does not); `pop esi;
mov esp,ebp; pop ebp; ret` 0x6eebbf-0x6eebc3, no
__security_check_cookie.

Store COUNT differs (exe 1 vptr store, ours 2) so the verdict lands
EQUAL(state) after vptr_norm zeroes the own-image vtable values --
the c77e710 Task-124 dtor-row precedent.  m_bOpen sits at the same
offset +0x24 both sides (PDB-live-checked), so the open/closed branch
is driven for real on both sides.

CloseFile and the CFile dtor are stubbed as watched callees on BOTH
sides (symmetric: both sides fire them in the open set, neither in
the closed set) -- their real bodies (exe CloseFile frees
+0x14/+0x18/+0x1C through operator delete 0x7fc984; ours' MFC-compat
CFile teardown) are out of this row's fixture reach, matching the
c787ba0 treatment of CloseFile.

Sets: 'closed' (m_bOpen 0 -- vptr store(s) + CFile dtor only),
'open' (m_bOpen 1 -- CloseFile fired between them).

Precedents: c77e710 (dtor-case skeleton, vptr_norm + EQUAL(state)
store-count divergence), c787ba0 (CloseFile stub shape), c78a7e0
(CResFile member offsets live-checked, max(this_size, our_end) blob).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'clfile': 0x78A080,  # CResFile::CloseFile()
    'cfdt': 0x7FD5DF,    # CFile::~CFile (complete dtor, direct call)
}

OURS = {
    'clfile': ('map', '?CloseFile@CResFile@@QAEHXZ'),
    'cfdt': ('map', '??1CFile@@UAE@XZ'),
}

CASE = {
    'name': 'CResFile::~CResFile',
    'short': 'CResFile::~CResFile',
    'exe': 0x7898F0,
    'ours': ('map', '??1CResFile@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResFile',
    'this_size': 0x3C,
    'members': ('m_bOpen', 'm_cFile'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    # Live-check ours against the exe literals: m_bOpen `[esi+0x24]`
    # 0x789913/0x6eeb95 and the embedded CFile `lea ecx,[esi+0x28]`
    # 0x789927/0x6eeba6.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rf = layout.our_offsets(pdb, 'CResFile')
        assert rf['m_bOpen'][0] == 0x24, rf['m_bOpen']
        assert rf['m_cFile'][0] == 0x28, rf['m_cFile']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    if inp['open']:
        m.set_this(0x24, struct.pack('<I', 1))

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched callees (the compared stream) --------------------------
    # CloseFile(): int return, value discarded by the dtor.
    stub('CResFile::CloseFile', 'clfile', 0, 0, rets=[1])
    # ~CFile() on the embedded member; return void.
    stub('CFile::~CFile', 'cfdt', 0, 0, default={'ret': 0})

    return m


SETS = {
    # m_bOpen clear: vptr store(s) + embedded CFile dtor only.
    'closed': dict(open=False),
    # m_bOpen set: CloseFile fires before the CFile dtor.
    'open': dict(open=True),
}
