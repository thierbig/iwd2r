"""CDimm::DirectoryCopyFiles (exe 0x784170) - BOOL thiscall(CString
sSource, CString sDest): copies every non-directory file of a
directory via FindFirstFileA/FindNextFileA/CopyFileA.  Entry:
ResolveFileName(g_pChitin->0x1916, sSource) -> sResolvedSource, the
same for sDest; WriteSetUp(sDest + "foo.bar") false -> return FALSE;
sPattern = sSource + "*.*"; FindFirstFileA(sPattern, &fd) ==
INVALID_HANDLE_VALUE -> return FALSE (no FindClose); loop: skip
entries with (attr & 0x10) == 0x10, else CopyFileA(src + name, dst +
name) false -> bResult = FALSE (sticky); while FindNextFileA;
FindClose; return bResult.

Decoded identical on both sides (call-for-call); this case is the
parity proof, no src fix.

Fixture: this = CDimm blob, never dereferenced (every callee is a
stub; the exe keeps its 6 empty CString locals as inline
afxEmptyString stores on the STACK, outside the compared band; ours
calls the plain CString ctor on the same stack locals - inline_ok
stub drops that shape-only call).  sSource/sDest are 4-byte ref arg
blocks; nobody dereferences them (ResolveFileName is stubbed).  All
receivers/args are masked (arg_masks[0] = receiver per Task 182), so
the compared lane is call name + per-call ret only.  g_pChitin
planted both sides (exe cell 0x8CF6D8, ours 0xED5368) onto a shared
chitin band; the exe IAT cells ffd 0x8472E8 / fna 0x847274 / cpf
0x847278 / fcl 0x8472EC (verified against the prologue's mov edi,[cpf]
/ mov ebp,[fna] register loads: CopyFileA is called via edi at
0x78434c, FindNextFileA via ebp at 0x78435c) are re-planted to a
synthetic page.  Set sensitivity is driven by stub RET flips:
WriteSetUp false, FindFirstFileA INVALID, attr 0x10, CopyFileA false,
FindNextFileA sequences.  FindFirstFileA fills the find-data buffer
through rets_writes (attr dword at buf+0, "abc" at buf+0x24 = the
real WIN32_FIND_DATAA cFileName offset) so the loop reads a
deterministic name.

Per-side conv/pop (call SHAPE differs, semantics identical): the exe
calls the FS functions stdcall through the IAT (callee pops
8/8/12/4) and operator+ as an sret callee-pops-12; ours calls the
static iwd2r_platform / iwd2r_compat wrappers (cdecl, caller pops 0
- the `add esp, N` at the call site).  Shared-shape thiscalls
(ResolveFileName 2/8, WriteSetUp 2/8, operator= 1/4, CString dtor
0/0) are stubbed once per side at the real map addresses.
"""
import struct

CASE = {
    'name': 'CDimm::DirectoryCopyFiles',
    'short': 'CDimm::DirectoryCopyFiles',
    'exe': 0x784170,
    'ours': ('map', '?DirectoryCopyFiles@CDimm@@QAEHABVCString@@0@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'res_orig': 0x781AC0,   # CAliasList::ResolveFileName(s, out)
        'res_ours': ('map', '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
        'wsu_orig': 0x789480,   # CDimm::WriteSetUp(s, out)
        'wsu_ours': ('map', '?WriteSetUp@CDimm@@QAEHABVCString@@AAV2@@Z'),
        'opass_orig': 0x7FCD07,  # CString::operator=(CString const&)
        'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,  # CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'concat_orig': 0x7FCE63,  # CString operator+(CString const&, char const*)
        'concat_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'ffd_ours': ('map', '?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z'),
        'fna_ours': ('map', '?FindNextFileA@@YAHPAXPAUWIN32_FIND_DATAA@@@Z'),
        'cpf_ours': ('map', '?CopyFileA@@YAHPBD0H@Z'),
        'fcl_ours': ('map', '?FindClose@@YAHPAX@Z'),
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
    'returns': 'u32',
}

# Per-set inputs: res (the two ResolveFileName rets), w (WriteSetUp
# ret), fd (find-data attribute dword; None -> FindFirstFileA fails),
# nexts (FindNextFileA rets, last 0), c (CopyFileA ret).
SETS = {
    # happy path: one file copied, FindClose, return TRUE
    'ok': dict(),
    # ResolveFileName TRUE -> the operator= fallbacks are skipped
    'resolved': dict(res=[1, 1]),
    # WriteSetUp false -> return FALSE before FindFirstFileA
    'writefail': dict(w=0),
    # FindFirstFileA INVALID_HANDLE_VALUE -> return FALSE, NO FindClose
    'findfail': dict(fd=None),
    # directory entry: skipped, CopyFileA never called, return TRUE
    'dirskip': dict(fd=0x10),
    # CopyFileA false -> bResult sticky FALSE, return FALSE
    'copyfail': dict(c=0),
    # empty directory: zero iterations, FindClose still runs
    'noiter': dict(nexts=[0]),
    # two files then end: two iterations, CopyFileA twice
    'nextfail2': dict(nexts=[1, 1, 0]),
}

IAT = {'ffd': 0x8472E8, 'fna': 0x847274, 'cpf': 0x847278,
       'fcl': 0x8472EC}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]

    this = blk_alloc(CASE['this_size'])
    args = blk_alloc(0x10)
    chitin = blk_alloc(0x20)
    page = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'],
                [('sSource', args, 4, 'ref'),
                 ('sDest', args + 8, 4, 'ref')])

    m.uc.mem_write(a('gchitin'), pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        nraw = nargs + (1 if conv == 'thiscall' else 0)
        d = {'name': name, 'kind': kw.pop('kind', 'code'), 'addr': addr,
             'conv': conv, 'nargs': nargs, 'pop': pop,
             # mask 0 = ignore: string-literal and stack-temp arg
             # ADDRESSES legitimately differ per side (exe "foo.bar"
             # at 0x8b0908 vs ours' own literal; exe passes param_2
             # where ours passes a resolved stack copy).  The compared
             # lane is call name + per-call ret only.
             'arg_masks': [0] * nraw}
        d.update(kw)
        m.add_stub(d)

    # exe: FS calls stdcall through IAT cells -> kind 'iat' (the
    # harness plants the STUB_PAGE magic into the cell); ours: the
    # static platform wrappers, cdecl (caller pops).  rets are the
    # only compared lane here - per-side-equal constants or lists.
    conv_fs = 'stdcall' if side != 'ours' else 'cdecl'
    pop_fs = {'ffd': 8, 'fna': 8, 'cpf': 12, 'fcl': 4} if \
        side != 'ours' else {'ffd': 0, 'fna': 0, 'cpf': 0, 'fcl': 0}

    fd = inp.get('fd', 0x20)
    if fd is None:
        ffd_rets, ffd_rw = [0xFFFFFFFF], []
    else:
        ffd_rets, ffd_rw = [1], [[(1, [(fd, 4)] + [0] * 8 + [(0x636261, 4)])]]
    stub('FindFirstFileA', IAT['ffd'] if side != 'ours' else a('ffd'),
         conv_fs, 2, pop_fs['ffd'], rets=ffd_rets,
         rets_writes=ffd_rw or None, default={'ret': 0},
         kind='iat' if side != 'ours' else 'code')

    stub('FindNextFileA',
         IAT['fna'] if side != 'ours' else a('fna'),
         conv_fs, 2, pop_fs['fna'],
         rets=list(inp.get('nexts', [1, 0])), default={'ret': 0},
         kind='iat' if side != 'ours' else 'code')

    stub('CopyFileA', IAT['cpf'] if side != 'ours' else a('cpf'),
         conv_fs, 3, pop_fs['cpf'],
         default={'ret': inp.get('c', 1)},
         kind='iat' if side != 'ours' else 'code')

    stub('FindClose', IAT['fcl'] if side != 'ours' else a('fcl'),
         conv_fs, 1, pop_fs['fcl'], default={'ret': 0},
         kind='iat' if side != 'ours' else 'code')

    # shared-shape thiscalls: stubbed at the real map addresses on
    # both sides, identical conv/pop
    stub('ResolveFileName', a('res'), 'thiscall', 2, 8,
         rets=list(inp.get('res', [0, 0])), default={'ret': 0})
    stub('WriteSetUp', a('wsu'), 'thiscall', 2, 8,
         default={'ret': inp.get('w', 1)})
    stub('CString::operator=', a('opass'), 'thiscall', 1, 4,
         default={'ret': 0})
    stub('CString::~CString', a('dtor'), 'thiscall', 0, 0,
         default={'ret': 0})
    # operator+(CString const&, char const*): both sides pass the
    # sret pointer + 2 args (12 bytes); exe callee pops, ours caller
    # pops (`add esp, 0xc`).  Result never read - ret 0 constant.
    stub('CString::operator+', a('concat'), 'stdcall', 3,
         12 if side != 'ours' else 0, default={'ret': 0})

    # ours constructs its 6 stack CString locals via the plain ctor
    # (exe: inline afxEmptyString stores, no call) - shape-only call
    if side == 'ours':
        stub('CString::CString', a('ctor'), 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})
    return m
