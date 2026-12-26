"""0x43EA70 CBaldurProjector::~CBaldurProjector -- differential case.

exe body (/tmp/t154/dtor-probe.txt, 0x43EA70..0x43EC1F; SEH frame):
  drain m_lMovies: while m_nCount (+0x134): CPtrList::RemoveHead (0x7FBE77,
    real code, frees the node via operator delete) + operator delete(data)
  EnterCriticalSection(g_pChitin+0x3AC) via cell [0x8472CC]
  bink arm: m_hBink (+0x64A) -> BinkClose via fn-ptr (+0x672), m_hBink=NULL,
    CVidFont::Unload (+0x14A) 0x7A0880 -- ours compiles the same arm
    (0x492C57 call [esi+0x672]; 0x492C72 call CVidFont::Unload thunk)
  subtitles block (exe INLINES ~CProjectorSubtitles, 0x43EAFF-0x43EB7D):
    line-array free arm (skipped here: sub+8 planted 0), COM Release chain
    g_pChitin+0x3C4 -> +4 -> +0xA0 -> +0x20 -> vtable+8 stdcall, CString
    dtor, operator delete(psub), pProjectorSubtitles = NULL -- ours spells
    psub->Unload() + ::operator delete + psub=NULL (0x492C89 Unload,
    0x492C94 delete 0x4062f8, 0x492C9C store 0xED3CFC): a compile-shape
    divergence, so the exe-side inlined callees and ours-side Unload are
    all inline_ok; the compared content is the psub=NULL store (per-side
    image RVA -> EQUAL(state), machine.py:320) and the live operator
    delete of the same psub object would match but sits in the dropped
    set.  The array-free arm itself is exercised real-vs-real in row
    0x43F900's own case (Unload's), not stepped around here: with
    sub+8==0 both sides legitimately take the nothing-loaded arm.
  m_sCurrentMovieFileName = "" (this+0x64E): both sides call their own
    CString::operator=(char const*) with a per-side literal-pool pointer
    (exe 0x8C5CF8, ours 0xC494EB) -> inline_ok, per-side CRT internals
  FreeLibrary arm: m_hBinkDLL (+0x696) via cell [0x8472C0] (exe) /
    ?FreeLibrary@@ compat shim (ours)
  LeaveCriticalSection via [0x8472C8]
  compiler-emitted member dtor tail (CString +0x64E, CVidFont +0x14A,
    list +0x128, CUIManager +0x30, CWarp this; identical order both
    sides) -> inline_ok ret-only: these write per-side vtable VAs into
    members, which no masking lane normalizes; the tail's emission is
    already parity-waived as compiler machinery in docs/evidence/43EA70.md

The drain set plants one CNode (ours' inlined CList<void*> dtor unlink at
0x492BF0-0x492C38 vs exe's real CPtrList::RemoveHead at 0x7FBE77) with
next/prev NULL so both sides end head/tail/count at zero; the exe-side
node free and ours' two sized/unsized deletes are inline_ok.  The psub
COM chain is planted exe-side only through the fixture CChitin block
(g+0x3C4 chain) with the Release slot at vtable+8 (exe-confirmed); the
stub returns the receiver so the exe's trailing mov [eax+0x20],ebx lands
back in the fixture block.  g_pChitin is planted per side (exe flat
0x8CF6D8, ours' ?g_pChitin@@3 map symbol); ours derefs its own global in
the same EnterCS arm (0x492C3A).  BinkClose runs through the shared
fn-pointer slots (+0x672) at per-side hook addresses, both stdcall
pop 4 (Bink ABI is callee-cleaning on both sides).
"""
from pathlib import Path
from struct import pack

CASE = {
    'name': 'CBaldurProjector dtor teardown paths',
    'short': '~CBaldurProjector 0x43EA70',
    'exe': 0x43EA70,
    'ours': ('map', '??1CBaldurProjector@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurProjector',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'image': [],
    'extra': {
        'lcs': 0x8472C8,
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'ecs': 0x8472CC,
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'flib': 0x8472C0,
        'flib_ours': ('map', '?FreeLibrary@@YAHPAUHINSTANCE__@@@Z'),
        'bclose': 0x78E6E0,
        'bclose_ours': ('map', '?WaitForSingleObject@@YAIPAXI@Z'),
        'csop': 0x7FCD57,
        'csop_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'csdt': 0x7FCC1A,
        'csdt_ours': ('map', '??1CString@@QAE@XZ'),
        'vfdt': 0x792D10,
        'vfdt_ours': ('map', '??1CVidFont@@QAE@XZ'),
        'obdt': 0x7FB298,
        'obdt_ours': ('map', '??1?$CList@PAXPAX@@UAE@XZ'),
        'uidt': 0x4D3AB0,
        'uidt_ours': ('map', '??1CUIManager@@QAE@XZ'),
        'wadt': 0x7B5480,
        'wadt_ours': ('map', '??1CWarp@@UAE@XZ'),
        'opdel': 0x7FC984, 'opdel_ours': ('map', '??3@YAXPAX@Z'),
        'unload': 0x43F900,
        'unload_ours': ('map', '?Unload@CProjectorSubtitles@@QAEXXZ'),
        # ours' drain loop deletes through the sized overload (0x404b33
        # -> ??3@YAXPAXI@Z); exe frees nodes inside RemoveHead through
        # the same unsized 0x7FC984.  one NAME, per-side conv/nargs.
        'opdeln_ours': ('map', '??3@YAXPAXI@Z'),
        'release': 0x43EECB,
        'release_ours': ('map', '?EraseScreen@CVidMode@@UAEHII@Z'),
        'gch': 0x8CF6D8, 'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'psub': 0x8CFF30,
        'psub_ours': ('map', '?pProjectorSubtitles@CBaldurProjector@@'
                             '2PAVCProjectorSubtitles@@A'),
    },
}

# exe offsets ours' headers pin via static_assert (drift fails loudly)
H_BINK, P_BCLOSE, P_DLL = 0x64A, 0x672, 0x696
P_LIST, L_HEAD, L_TAIL, L_CNT = 0x128, 0x12C, 0x130, 0x134
G_CS, G_3C4 = 0x3AC, 0x3C4                 # CChitin pins (exe + static_assert)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO         # both sides allocate the same layout
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    g = blk_alloc(0x1040)      # CChitin: CS cell +0x3AC, COM chain +0x3C4
    vt = blk_alloc(0x100)      # this vtable (vptr_norm idiom)
    sub = blk_alloc(0x24)      # CProjectorSubtitles object (line array NULL)
    node = blk_alloc(0x10)     # list CNode: +0 next, +4 prev, +8 data
    rref = blk_alloc(8)        # CResRef payload behind the node
    c1 = blk_alloc(0x10)       # exe COM chain: g+0x3C4 -> c1 -> +4
    c2 = blk_alloc(0x30)       #   -> +0xA0 (trailing [eax+0x20] write may
    c3 = blk_alloc(0x30)       #      land in c2/c3; sized for both)
    wobj = blk_alloc(0x30)     # the released COM object
    vt4 = blk_alloc(0x10)      # its vtable: slot +8 = Release
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # -- plant -------------------------------------------------------------
    m.uc.mem_write(this + 0x0, pack('<I', vt))
    m.uc.mem_write(this + L_CNT, pack('<I', inp['cnt']))
    m.uc.mem_write(this + L_HEAD, pack('<I', node if inp['cnt'] else 0))
    m.uc.mem_write(node + 0, pack('<I', 0))
    m.uc.mem_write(node + 4, pack('<I', 0))
    m.uc.mem_write(node + 8, pack('<I', rref))
    m.uc.mem_write(this + H_BINK, pack('<I', 0x220100 if inp['hbink'] else 0))
    m.uc.mem_write(this + P_BCLOSE, pack('<I', a('bclose')))
    m.uc.mem_write(this + P_DLL, pack('<I', 0x220200 if inp['dll'] else 0))
    m.uc.mem_write(sub + 8, pack('<I', 0))    # line-array arm skipped
    m.uc.mem_write(a('gch'), pack('<I', g))
    m.uc.mem_write(a('psub'), pack('<I', sub if inp['sub'] else 0))
    if side == 'orig':
        # exe-inlined ~CProjectorSubtitles COM chain (0x43EB44..0x43EB77):
        # g+0x3C4 -> [c1+4] -> [c2+0xA0] -> [c3+0x20] -> vtbl+8 stdcall,
        # then mov [ret+0x20],0 lands back in the fixture block.
        m.uc.mem_write(g + G_3C4, pack('<I', c1))
        m.uc.mem_write(c1 + 4, pack('<I', c2))
        m.uc.mem_write(c2 + 0xA0, pack('<I', c3))
        m.uc.mem_write(c3 + 0x20, pack('<I', wobj))
        m.uc.mem_write(wobj + 0, pack('<I', vt4))
        m.uc.mem_write(vt4 + 8, pack('<I', a('release')))

    # -- stubs -------------------------------------------------------------
    kern = (lambda spec: dict(spec,
                              kind='iat' if side == 'orig' else 'code',
                              conv='stdcall' if side == 'orig' else 'cdecl'))
    m.add_stub(kern({'name': 'kernel32!EnterCriticalSection',
                     'addr': a('ecs'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 0}}))
    m.add_stub(kern({'name': 'kernel32!LeaveCriticalSection',
                     'addr': a('lcs'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 0}}))
    m.add_stub(kern({'name': 'kernel32!FreeLibrary',
                     'addr': a('flib'), 'nargs': 1,
                     'pop': 4 if side == 'orig' else 0,
                     'arg_masks': [None], 'default': {'ret': 1}}))
    m.add_stub({'name': 'BinkClose (this+0x672)', 'kind': 'code',
                'addr': a('bclose'), 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'default': {'ret': 0}})
    # per-side CString operator= and the compiler-emitted member dtor tail:
    # identical names, inline_ok (per-side CRT internals / vtable-VA writes)
    m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                'addr': a('csop'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('csdt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidFont::~CVidFont', 'kind': 'code',
                'addr': a('vfdt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CList<void*>::~CList', 'kind': 'code',
                'addr': a('obdt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUIManager::~CUIManager', 'kind': 'code',
                'addr': a('uidt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CWarp::~CWarp', 'kind': 'code',
                'addr': a('wadt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    # deletes: per-side decomposition (exe frees nodes inside RemoveHead,
    # ours inlines the unlink and deletes node+data through the sized
    # overload) -> inline_ok; the exe side's psub-block delete also fires
    # this shared unsized hook.
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': a('opdel'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    if side != 'orig':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': a('opdeln'), 'conv': 'cdecl', 'nargs': 2,
                    'pop': 0, 'arg_masks': [None, None], 'inline_ok': True,
                    'default': {'ret': 0}})
        # ours-only one-sided: the exe INLINES ~CProjectorSubtitles in its
        # dtor, so there is no exe-side Unload call to pair with; ours'
        # real Unload would deref the exe-only COM chain (0x494643 fault).
        m.add_stub({'name': 'CProjectorSubtitles::Unload', 'kind': 'code',
                    'addr': a('unload'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': 0}})
    if side == 'orig':
        # exe 0x43EB77: push eax; call [edx+8] -> stdcall, callee cleans.
        # return the receiver so the trailing mov [eax+0x20],ebx (0x43EB7D)
        # writes back into the fixture block instead of near-NULL.
        # inline_ok: ours' counterpart Release sits inside its stubbed
        # Unload (the compile-shape divergence this set documents).
        m.add_stub({'name': 'IDirectDrawSurface::Release', 'kind': 'code',
                    'addr': a('release'), 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': wobj}})
    # CVidFont::Unload (exe 0x7A0880 / ours ?Unload@CVidFont@@QAEXXZ) and
    # exe CPtrList::RemoveHead (0x7FBE77) run REAL on both sides: no stub.
    return m


W = {'cnt': 0, 'hbink': 0, 'sub': 0, 'dll': 0}
SETS = {
    'empty': dict(W),
    'movies': dict(W, cnt=1),
    'bink-unload': dict(W, hbink=1),
    'sub-teardown': dict(W, sub=1),
    'dll-free': dict(W, dll=1),
}
