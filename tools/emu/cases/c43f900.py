"""0x43F900 CProjectorSubtitles::Unload -- differential case.

exe body (docs/evidence/43F900.md, 0x43F900..0x43F9AF; SEH frame):
  line-array free arm: m_pLines (this+8) != 0 ->
    array_destruct(p, 8, [p-4] cookie, elem dtor 0x428F80)  0x7E78DE
    operator_delete(p-4)                                    0x7FC984
    [this+8] = 0
  surface arm: [gch 0x8CF6D8] -> +0x3C4 (pActiveEngine) -> +4 (pVidMode)
    -> +0xA0 (pSurfaces base) -> +0x20 (slot 8) -> vtable+8 stdcall
    Release, slot = 0
  tail: CString_Destruct(this+0)                            0x7FCC1A

  task-263 sweep addition: the pvm key used to be dead (chain planted
  unconditionally, nosurf == empty), so exe je 0x43f962 (pVidMode NULL)
  was unreached.  Now pvm=0 plants pVidMode NULL -- empty/lines reach the
  skip arm, nosurf (pvm=1, surf=0) still covers slot-NULL je 0x43f96f.

ours' compiled Unload (current build, 0x4945D0..0x494680) uses the SAME
member offsets live-verified in its disassembly: m_pLines [edi+8]
(0x4945f6), cookie [eax-4] (0x494602), elem size 8 (0x49460f), COM chain
[g+0x3c4] -> [eax+4] -> [esi+0xa0] -> [eax+0x20] (0x49463d-0x494650),
[m_pLines]=0 (0x494631), slot=0 (0x494662).  The free machinery is
per-side CRT/compiler emission (already waived in the front matter), so
it runs as inline_ok stubs: exe array_destruct 0x7E78DE vs ours' ILT
0x416743 -> ??_M@YGXPAXIHP6EX0@Z@Z (0xb9c18e, same 4-arg signature);
exe operator_delete(p) vs ours' ILT 0x41dfe8 -> sized ??_V@YAXPAXI@Z
(0xb9cee2, p-4 + n*8+4 -- one NAME, per-side nargs); CString dtor stubbed
inline_ok (exe 0x7FCC1A / ours ILT 0x420266 -> ??1CString@@QAE@XZ
0x900a50).  The element-dtor fn-pointer arg is masked (per-side VAs).
Release dispatches FOR REAL through the planted surface vtable; the slots
differ by ABI: exe COM vtable +8, ours' compat surface vtable +4
(call [eax+4], 0x494659) -- the fixture plants each side's own slot at
per-side hook addresses (exe dead nop-pad 0x43EECB / ours' unused
EraseScreen symbol), receiver compared unmasked.
"""
from pathlib import Path
from struct import pack

CASE = {
    'name': 'CProjectorSubtitles::Unload teardown paths',
    'short': 'CProjectorSubtitles::Unload 0x43F900',
    'exe': 0x43F900,
    'ours': ('map', '?Unload@CProjectorSubtitles@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectorSubtitles',
    'this_size': 0x24,   # exe: operator new(0x24) at 0x43ED4B (EngineActivated)
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': False,  # not polymorphic: this+0 is m_sText, no vtable
    'image': [],
    'extra': {
        'gsz': 0x7E78DE,
        'gsz_ours': ('map', '??_M@YGXPAXIHP6EX0@Z@Z'),
        'opda': 0x7FC984,
        'opda_ours': ('map', '??_V@YAXPAXI@Z'),
        'csdt': 0x7FCC1A,
        'csdt_ours': ('map', '??1CString@@QAE@XZ'),
        'release': 0x43EECB,
        'release_ours': ('map', '?EraseScreen@CVidMode@@UAEHII@Z'),
        'gch': 0x8CF6D8,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

# exe facts (decompile + disasm of 0x43F900)
P_TEXT, P_LINES = 0x0, 0x8
ELEM, G_PAE, PVM, SURF, SLOT8 = 8, 0x3C4, 4, 0xA0, 0x20
VREL = 8                        # exe COM vtable Release slot


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO          # both sides allocate the same layout
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    g = blk_alloc(0x400)       # CChitin: pActiveEngine cell +0x3C4
    eng = blk_alloc(0x10)      # pActiveEngine target
    vm2 = blk_alloc(0x100)     # pVidMode
    surf = blk_alloc(0x24)     # pSurfaces base; slot 8 at +0x20
    wobj = blk_alloc(0x30)     # the released surface object
    vt4 = blk_alloc(0x10)      # its vtable
    raw = blk_alloc(4 + 2 * ELEM)  # array-new block: cookie + 2 lines
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    ptext, plines = P_TEXT, P_LINES
    psurf, epvm = SURF, PVM
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        coff = layout.our_offsets(pdb, 'CProjectorSubtitles')
        ptext, plines = coff['m_sText'][0], coff['m_pLines'][0]
        psurf = layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0]
        epvm = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]

    lineptr = raw + 4 if inp['lines'] else 0
    m.uc.mem_write(raw, pack('<I', 2))          # array-new cookie
    m.uc.mem_write(this + ptext, pack('<II', 0, 0))
    m.uc.mem_write(this + plines, pack('<I', lineptr))
    m.uc.mem_write(a('gch'), pack('<I', g))
    m.uc.mem_write(g + G_PAE, pack('<I', eng))
    m.uc.mem_write(eng + epvm, pack('<I', vm2 if inp['pvm'] else 0))
    m.uc.mem_write(vm2 + psurf, pack('<I', surf))
    m.uc.mem_write(surf + SLOT8, pack('<I', wobj if inp['surf'] else 0))
    m.uc.mem_write(wobj + 0, pack('<I', vt4))
    # Release slot: exe COM vtable +8, ours' compat surface vtable +4
    m.uc.mem_write(vt4 + (VREL if side == 'orig' else 4),
                   pack('<I', a('release')))

    # -- stubs -------------------------------------------------------------
    # per-side CRT/compiler-emitted free machinery: inline_ok, args masked
    # (exe 0x7E78DE array_destruct vs ours' 4-arg vector-dtor iterator;
    # the element-dtor fn pointer is a per-side VA)
    m.add_stub({'name': 'array_destruct (eh vector dtor iterator)',
                'kind': 'code', 'addr': a('gsz'), 'conv': 'stdcall',
                'nargs': 4, 'pop': 16, 'arg_masks': [None] * 4,
                'inline_ok': True, 'default': {'ret': 0}})
    # operator delete[]: exe frees p-4 through the unsized 1-arg helper,
    # ours through the sized 2-arg one (p-4, n*8+4) -- one NAME,
    # per-side nargs (c43ea70 opdel/opdeln idiom)
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': a('opda'), 'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'arg_masks': [None] * (1 if side == 'orig' else 2),
                'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('csdt'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    # Release dispatches for real on both sides, but the ABI differs by
    # side: the exe's COM vtable call pushes the receiver on the stack
    # (stdcall, callee cleans 4); ours' compat call keeps it in ECX with
    # no stack args (thiscall, nothing to clean, 0x494659).  One NAME.
    if side == 'orig':
        m.add_stub({'name': 'IDirectDrawSurface::Release', 'kind': 'code',
                    'addr': a('release'), 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'IDirectDrawSurface::Release', 'kind': 'code',
                    'addr': a('release'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}})
    return m


W = {'lines': 0, 'pvm': 0, 'surf': 0}
SETS = {
    'empty': dict(W),                          # pVidMode NULL: skip arm je 0x43f962
    'lines': dict(W, lines=1),                 # + array free arm
    'nosurf': dict(W, pvm=1),                  # chain read, slot NULL je 0x43f96f
    'full': dict(W, lines=1, pvm=1, surf=1),   # everything, Release fires
}
