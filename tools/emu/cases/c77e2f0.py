"""Emulate CRes::~CRes (exe 0x77E2F0) against ours.

exe shape (iwd2.exe):
  0x77E30D  mov [esi], 0x85DA70            ; CRes vtable
  0x77E313  mov [esi+0x1C], 0              ; m_nResSizeActual = 0
  0x77E31A  mov eax, [0x8CF6D8]            ; g_pChitin
  0x77E332  call 0x785C10                  ; cDimm.Dump(this, 1, 0)
            (ecx = [g_pChitin]+0x542 = CChitin::cDimm)
  0x77E337  add esi, 0x20                  ; field_20 CCriticalSection
  0x77E342  mov [esi], 0x848218            ; crit vtable
  0x77E349  call [0x8472D0]                ; DeleteCriticalSection(&crit+8)
  0x77E351  call 0x7E6C89                  ; CSyncObject::~CSyncObject(crit)
  0x77E365  ret                            ; void, no stack args

ours: src/CRes.cpp ~CRes() { m_nResSizeActual = 0;
g_pChitin->cDimm.Dump(this, 1, 0); } + implicit CCriticalSection member
dtor (ours' shim stores its own crit vtable and frees the software mutex
through the CRT free import).

Treatments (disclosed, per c799eb0/c5579b0 precedent):
  - CDimm::Dump stubbed both sides (thiscall 3 args, no action) -- its
    body walks CDimm demand lists we do not model.
  - exe crit teardown: DeleteCriticalSection IAT stub + CSyncObject dtor
    stub, orig-side only, inline_ok; ours: CRT free import stub
    inline_ok (ours' CCriticalSection shim frees its own mutex heap
    block through it).
  - vptr_norm True: the CRes and CCriticalSection vtable stores are
    per-image normalized.
  - g_pChitin seeded on each side (exe literal 0x8CF6D8 / ours map
    symbol) with a value that makes [g_pChitin]+cDimmOff land on the
    same bump-allocated chitin block on both sides; ours' cDimm offset
    read live via layout.our_offsets (exe 0x542).
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CRes::~CRes',
    'short': 'dtor: m_nResSizeActual=0, cDimm.Dump(this,1,0), CS teardown',
    'exe': 0x77E2F0,
    'ours': 'CRes::~CRes',
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gpc_orig': 0x8CF6D8,          # exe g_pChitin
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cdim_off': 0x542,             # exe CChitin::cDimm (ours via layout)
        'dump_orig': 0x785C10,         # exe CDimm::Dump (call @0x77E332)
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'delcs_orig': 0x8472D0,        # exe IAT DeleteCriticalSection
        'csobjdtor_orig': 0x7E6C89,    # exe CSyncObject::~CSyncObject
        'free_ours': ('import', 'free'),
    },
    'returns': 'void',
}

# fixture keys: rsa (m_nResSizeActual @+0x1C), nid (m_nID @+0x4C),
# f40 (field_40 @+0x40) -- the dtor zeroes only rsa; nid/f40 confirm
# no stray stores.
SETS = {
    's1_base':      dict(rsa=0, nid=0, f40=0),
    's2_rsa':       dict(rsa=0x1234, nid=0, f40=0),
    's3_untouched': dict(rsa=0x55, nid=0x77, f40=0xA1B2C3D4),
}

_EXE_OFFS = {'rsa': 0x1C, 'nid': 0x4C, 'f40': 0x40}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cdim_off = layout.our_offsets(pdb, 'CChitin')['cDimm'][0]
        cres = layout.our_offsets(pdb, 'CRes')
        off_rsa = cres['m_nResSizeActual'][0]
        off_nid = cres['m_nID'][0]
        off_f40 = cres['field_40'][0]
    else:
        cdim_off = CASE['extra']['cdim_off']
        off_rsa = _EXE_OFFS['rsa']
        off_nid = _EXE_OFFS['nid']
        off_f40 = _EXE_OFFS['f40']

    # fresh zeroed this block
    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    # seed the preset fields (same bump sequence on both sides keeps the
    # this-block address identical).
    m.uc.mem_write(vm + off_rsa, pack('<I', inp['rsa']))
    m.uc.mem_write(vm + off_nid, pack('<I', inp['nid']))
    m.uc.mem_write(vm + off_f40, pack('<I', inp['f40']))

    # g_pChitin -> chitin block so [g_pChitin]+cdim_off is the cDimm the
    # Dump stub receives (identical value on both sides).
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['gpc_' + side], pack('<I', chitin & 0xFFFFFFFF))

    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                'addr': addrs['dump_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    if side == 'orig':
        # exe inlines the CS teardown: DeleteCriticalSection on &crit+8
        # (@0x77E349), then CSyncObject::~CSyncObject (@0x77E351).
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcs_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
        m.add_stub({'name': 'CSyncObject::~CSyncObject', 'kind': 'code',
                    'addr': addrs['csobjdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    else:
        # ours' CCriticalSection shim frees its own mutex heap block
        # through the CRT import.
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m
