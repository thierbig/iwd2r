"""Emulate CResCell::~CResCell (exe 0x77F450) against ours.

exe shape (iwd2.exe):
  0x77F46D  mov [esi], 0x85DB00            ; CResCell destroying-dtor vtable
  0x77F47B  call 0x77F860                  ; ResRefChange()
  0x77F480  mov [esi], 0x85DA70            ; inlined ~CRes: CRes vtable
  0x77F486  mov [esi+0x1C], 0              ; m_nResSizeActual = 0
  0x77F48D  mov eax, [0x8CF6D8]            ; g_pChitin
  0x77F4A5  call 0x785C10                  ; cDimm.Dump(this, 1, 0)
            (ecx = [g_pChitin]+0x542 = CChitin::cDimm)
  0x77F4AA  add esi, 0x20                  ; field_20 CCriticalSection
  0x77F4B5  mov [esi], 0x848218            ; crit vtable
  0x77F4BC  call [0x8472D0]                ; DeleteCriticalSection(&crit+8)
  0x77F4C4  call 0x7E6C89                  ; CSyncObject::~CSyncObject(crit)
  ret (void, no stack args)

ours: src/CResCell.cpp ~CResCell() { ResRefChange(); } + compiler
generated base ~CRes (verified EQUAL in c77e2f0: m_nResSizeActual = 0,
g_pChitin->cDimm.Dump(this, 1, 0), CCriticalSection shim teardown).

Treatments (disclosed, per c77e2f0 precedent):
  - CResCell::ResRefChange stubbed both sides (void, no action) -- its
    body (CSingleLock + delete family) is row 13's own target; here it
    must not run so the dtor's own stores stay comparable.
  - CDimm::Dump stubbed both sides (thiscall 3 args, no action) -- walks
    CDimm demand lists we do not model.
  - exe crit teardown: DeleteCriticalSection IAT stub + CSyncObject dtor
    stub, orig-side only, inline_ok; ours: CRT free import stub
    inline_ok (ours' CCriticalSection shim frees its own mutex heap
    block through it).
  - vptr_norm True: the CResCell / CRes / CCriticalSection vtable stores
    are per-image normalized.
  - g_pChitin seeded on each side (exe literal 0x8CF6D8 / ours map
    symbol) so [g_pChitin]+cDimmOff lands on the same bump-allocated
    chitin block on both sides; ours' cDimm offset read live via
    layout.our_offsets (exe 0x542).
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CResCell::~CResCell',
    'short': 'dtor: ResRefChange(), ~CRes inline (rsa=0, cDimm.Dump, CS teardown)',
    'exe': 0x77F450,
    'ours': 'CResCell::~CResCell',
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rrc_orig': 0x77F860,          # exe CResCell::ResRefChange (call @0x77F47B)
        'rrc_ours': ('map', '?ResRefChange@CResCell@@QAEXXZ'),
        'gpc_orig': 0x8CF6D8,          # exe g_pChitin
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cdim_off': 0x542,             # exe CChitin::cDimm (ours via layout)
        'dump_orig': 0x785C10,         # exe CDimm::Dump (call @0x77F4A5)
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'delcs_orig': 0x8472D0,        # exe IAT DeleteCriticalSection
        'csobjdtor_orig': 0x7E6C89,    # exe CSyncObject::~CSyncObject
        'free_ours': ('import', 'free'),
    },
    'returns': 'void',
}

# fixture keys: rsa (m_nResSizeActual @exe +0x1C), nid (m_nID @exe +0x4C),
# f40 (field_40 @exe +0x40), fls (m_nFrameListSize @exe +0x68, WORD),
# bh (m_bCacheHeader @exe +0x7E) -- the dtor itself zeroes only rsa;
# the rest confirm no stray stores (ResRefChange is stubbed).
SETS = {
    's1_base':      dict(rsa=0, nid=0, f40=0, fls=0, bh=0),
    's2_rsa':       dict(rsa=0x1234, nid=0, f40=0, fls=0, bh=0),
    's3_stray':     dict(rsa=0x55, nid=0x77, f40=0xA1B2C3D4, fls=0xBEEF, bh=1),
}

_EXE_OFFS = {'rsa': 0x1C, 'nid': 0x4C, 'f40': 0x40,
             'fls': 0x68, 'bh': 0x7E}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cdim_off = layout.our_offsets(pdb, 'CChitin')['cDimm'][0]
        cres = layout.our_offsets(pdb, 'CRes')
        offs = dict(rsa=cres['m_nResSizeActual'][0], nid=cres['m_nID'][0],
                    f40=cres['field_40'][0])
        ccell = layout.our_offsets(pdb, 'CResCell')
        offs['fls'] = ccell['m_nFrameListSize'][0]
        offs['bh'] = ccell['m_bCacheHeader'][0]
    else:
        cdim_off = CASE['extra']['cdim_off']
        offs = dict(_EXE_OFFS)

    # fresh zeroed this block (ours' CResCell is larger; snapshot stays
    # at the exe size so per-image layout drift beyond it is dropped).
    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    # seed the preset fields (same bump sequence on both sides keeps the
    # this-block address identical).
    m.uc.mem_write(vm + offs['rsa'], pack('<I', inp['rsa']))
    m.uc.mem_write(vm + offs['nid'], pack('<I', inp['nid']))
    m.uc.mem_write(vm + offs['f40'], pack('<I', inp['f40']))
    m.uc.mem_write(vm + offs['fls'], pack('<H', inp['fls']))
    m.uc.mem_write(vm + offs['bh'], pack('<B', inp['bh']))

    # g_pChitin -> chitin block so [g_pChitin]+cdim_off is the cDimm the
    # Dump stub receives (identical value on both sides).
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['gpc_' + side], pack('<I', chitin & 0xFFFFFFFF))

    m.add_stub({'name': 'CResCell::ResRefChange', 'kind': 'code',
                'addr': addrs['rrc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                'addr': addrs['dump_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    if side == 'orig':
        # exe inlines the CS teardown: DeleteCriticalSection on &crit+8
        # (@0x77F4BC), then CSyncObject::~CSyncObject (@0x77F4C4).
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
