"""Emulate CRes::SetID (exe 0x77E630) against ours.

exe shape (iwd2.exe):
  0x77E633  mov eax, [esi+0x4C]          ; m_nID
  0x77E638  je 0x77E661                  ; m_nID == 0 -> skip the reset
  0x77E63A  mov [esi+0x1C], 0            ; m_nResSizeActual = 0
  0x77E641  mov eax, [0x8CF6D8]          ; g_pChitin
  0x77E651  call 0x785C10                ; cDimm.Dump(this, 0, 0)
  0x77E65A  mov [esi+0x4C], ecx          ; m_nID = nID  (both arms)
  0x77E65E  ret 4                        ; void, 1 stack arg

ours: src/CRes.cpp SetID() -- same guard, reset, Dump and store; the
implicit CCriticalSection member is untouched here (no teardown).

Treatments (disclosed, same as c77e2f0): CDimm::Dump stubbed both sides
(thiscall 3 args, no action); g_pChitin seeded per side (exe literal
0x8CF6D8 / ours map symbol) so both sides compute the same cDimm
address; ours' cDimm offset read live via layout.our_offsets (exe
0x542). No crit teardown runs in this function.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CRes::SetID',
    'short': 'm_nID!=0 -> m_nResSizeActual=0 + Dump(this,0,0); m_nID=nID',
    'exe': 0x77E630,
    'ours': 'CRes::SetID',
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'gpc_orig': 0x8CF6D8,          # exe g_pChitin
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cdim_off': 0x542,             # exe CChitin::cDimm (ours via layout)
        'dump_orig': 0x785C10,         # exe CDimm::Dump (call @0x77E651)
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
    },
    'returns': 'void',
}

# fixture keys: rsa (m_nResSizeActual @+0x1C), nid (m_nID @+0x4C),
# new (the nID stack arg).
SETS = {
    's1_skip_zero': dict(rsa=0x11, nid=0, new=0x3F),
    's2_reset':     dict(rsa=0x22, nid=5, new=0x3F),
    's3_to_zero':   dict(rsa=0x33, nid=0x77, new=0),
}

_EXE_OFFS = {'rsa': 0x1C, 'nid': 0x4C}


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
    else:
        cdim_off = CASE['extra']['cdim_off']
        off_rsa = _EXE_OFFS['rsa']
        off_nid = _EXE_OFFS['nid']

    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('nID', a0, 4, 'val')])

    m.uc.mem_write(vm + off_rsa, pack('<I', inp['rsa']))
    m.uc.mem_write(vm + off_nid, pack('<I', inp['nid']))
    m.uc.mem_write(a0, pack('<I', inp['new']))

    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['gpc_' + side], pack('<I', chitin & 0xFFFFFFFF))

    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                'addr': addrs['dump_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m
