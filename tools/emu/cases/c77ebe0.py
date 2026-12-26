"""Case 0x77EBE0 CResBitmap::~CResBitmap (complete dtor) vs ours.

exe body (listing 77EBE0.obj / docs/evidence/77EBE0.md):
  0x77ebfd  vptr <- 0x85da70 (CResBitmap)
  0x77ec03  [this+0x1C] <- 0           (m_nResSizeActual = 0)
  0x77ec0a-22 g_pChitin [0x8cf6d8]; ecx = chitin+0x542;
            CDimm::Dump(ecx, this, 1, 0) 0x785c10
  0x77ec27-39 this+0x20 = the CCriticalSection member:
            vptr <- 0x848218; DeleteCriticalSection(IAT 0x8472d0, this+0x28)
  0x77ec3f-41 ecx = this+0x20; call 0x7e6c89 (~CSyncObject: vptr,
            CloseHandle(IAT 0x847320, m_hObject at +4) when nonzero)
  SEH frame 0x77ebe0-f4; bare ret (thiscall, no stack args).

ours body (iwd2r.exe listing):
  0x6ea550  ??1CResBitmap: vptr <- 0xc69df4, tail-jmp ??1CRes 0x6e9cf0
  0x6e9d15  vptr <- 0xc69c28 (CRes); [esi+0x1C] <- 0
  0x6e9d22-33 g_pChitin [0xecc280]; ecx = chitin+0x542;
            Dump via ILT 0x401dcf (this, 1, 0)
  0x6e9d38-49 CS shim teardown: push 0x30, push [esi+0x24], vptr <- 0xc4b6b4,
            call sized operator delete (ILT 0x404b33 -> ??3@YAXPAXI@Z, frees
            NULL through the IAT free slot; Task 130 lesson), add esp,8.

Stub plan:
  CDimm::Dump: stubbed on both sides, COMPARED (thiscall, 3 stack args,
    pop 12) -- the one real call both bodies share.
  exe-only, inline_ok (ours' compat shim has no Win32 CS):
    DeleteCriticalSection IAT slot 0x8472d0 (stdcall pop 4)
    ~CSyncObject 0x7e6c89 (thiscall pop 0; stubbed rather than run so the
    exe-only CloseHandle IAT slot never needs a fixture)
  ours-only, inline_ok: free import (the sized delete's substrate; the
    seeded shim pointer is NULL so free(NULL) -- no state either side).

Fixture: this = CResBitmap blk (0x6C); [field_20+4] (exe m_hObject /
ours shim pointer) seeded 0 in every set so neither side writes it back;
sets vary members the dtor never reads (pBitmapData/bParsed/nColors/
pColorTable) plus m_nResSizeActual which BOTH sides overwrite with 0.
vptr_norm on: both bodies write different vtable constants (this+0 and
this+0x20) that must normalize away.
"""

import struct

CASE = {
    'name': 'CResBitmap::~CResBitmap',
    'short': 'ResBitmap::~CResBitmap',
    'exe': 0x77EBE0,
    'ours': ('map', '??1CResBitmap@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x6C,
    'members': ('m_nResSizeActual', 'field_20', 'bParsed', 'nColors',
                'pBitmapData', 'pColorTable'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'dump_orig': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'delcs_orig': 0x8472D0,      # IAT: DeleteCriticalSection
        'sync_orig': 0x7E6C89,       # ~CSyncObject (CloseHandle inside)
        'free_ours': ('import', 'free'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}

SETS = {
    's1-plain': dict(),
    's2-dirty-ressize-bmdata': dict(ressize=0x11223344, bmdata=0xBEEF0000),
    's3-dirty-bparsed-ncolors': dict(bparsed=1, ncolors=7,
                                     colortab=0xCAFEBABE),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x400)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # exe 0x77ec03 [esi+0x1C]=0 / ours 0x6e9d1b -- both overwrite it.
    ressize = off.get('m_nResSizeActual', 0x1C)
    m.uc.mem_write(this + ressize,
                   struct.pack('<I', inp.get('ressize', 0)))
    # exe ~CSyncObject reads [field_20+4] (m_hObject 0x7e6c8c);
    # ours sized-delete reads [esi+0x24] (0x6e9d3a).  Seeded 0: neither
    # side writes it back (exe CloseHandle skipped, ours free(NULL)).
    csdata = off.get('field_20', 0x20) + 4
    m.uc.mem_write(this + csdata, struct.pack('<I', 0))
    # Members the dtor never reads -- equal seeds, untouched by both.
    if 'bParsed' in off:
        m.uc.mem_write(this + off['bParsed'],
                       struct.pack('<I', inp.get('bparsed', 0)))
        m.uc.mem_write(this + off['nColors'],
                       struct.pack('<I', inp.get('ncolors', 0)))
        m.uc.mem_write(this + off['pBitmapData'],
                       struct.pack('<I', inp.get('bmdata', 0)))
        m.uc.mem_write(this + off['pColorTable'],
                       struct.pack('<I', inp.get('colortab', 0)))

    if side == 'orig':
        m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                    'addr': addrs['dump_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0})
        # exe-only teardown substrate; ours' compat CS shim frees a heap
        # pointer instead.  inline_ok: excluded from calls_eq by design.
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcs_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
        m.add_stub({'name': '~CSyncObject', 'kind': 'code',
                    'addr': addrs['sync_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                    'addr': addrs['dump_ours'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0})
        # Task 130 lesson: ours' sized operator delete free()s the shim
        # pointer (NULL here) through the IAT free slot -- stub inline_ok
        # no-action; the exe has no free call in this body.
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
    return m
