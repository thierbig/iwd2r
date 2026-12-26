"""CNetwork::~CNetwork (0x7A4440)
-- single-player teardown: close an established session, clear the
   enumerated flag, free the five service-provider connection objects,
   delete the two critical sections, destroy the embedded system window
   and the string/array members.

Shapes
------
exe   (vanilla iwd2.exe 0x7A4440): __thiscall, no stack args, ret.
      Gate: if m_bConnectionEstablished (this+0x6E0) -> OnCloseSession
      0x7A5A60.  Then m_bServiceProviderEnumerated (this+0x1A) = FALSE.
      Five-iteration loop over m_pServiceProviderConnections
      (this+0x24, 4-byte stride): non-NULL entries -> operator delete
      0x7FC984 (cdecl, pop 0).  if (m_nServiceProvider (this+0x1C) != 0)
      EnterCS / DirectPlay Release x2 / LeaveCS -- DEAD at SERV_PROV_NULL
      (0), the only provider reachable in this build (ADR 0002 removed
      the DirectPlay side; ours omits the arm -- documented divergence,
      see evidence 7A4440.md).  DeleteCriticalSection (IAT 0x8472D0,
      stdcall pop 4) on &field_F6A (this+0xF6A) then &field_F52
      (this+0xF52).  Inlined ~CNetworkWindow for the embedded
      m_SystemWindow (this+0xACA): byte m_bInitialized=FALSE at +0xACA,
      then CObList_Destruct 0x7FB298 on +0xAF4 (outgoing) and +0xAD8
      (incoming).  Compiler tail in reverse declaration order: ??_M
      ehvec array destruct 0x7E78DE (stdcall ret 0x10) over
      m_pSlidingWindow (this+0x79A, stride 0x88, 6), m_psPlayerName
      (this+0x736, 4, 6), field_702 (this+0x702, 4, 6), m_psSessionName
      (this+0x12A, 4, 0x40), m_psModemAddress (this+0xAA, 4, 0x14),
      m_serviceProviderNames (this+0x38, 4, 5); ~CString 0x7FCC1A on
      +0x792, +0x6FE, +0x6F4, +0x6F0, +0x6EC, +0x682, +0x67C, +0xFE,
      +0xFA.
ours  (src/CNetwork.cpp:1279, map ??1CNetwork@@QAE@XZ -> 0x6AC500):
      same stream minus the dead m_nServiceProvider arm.  ILT thunks:
      OnCloseSession 0x41ABCC->0x6AE860, operator delete 0x40635C->
      0xBA0775, DeleteCriticalSection wrapper 0x414B64->0x88D430 (cdecl
      pop 0 -- ours statically links, hence the per-side conv/pop),
      ??1CNetworkWindow 0x410785->0x6AC6E0 (REAL call -- exe inlined it
      into the +0xACA byte store + two oblist calls), ??_M@YGXPAXIIP6EX0@
      Z@Z 0x4168BF->0xB9F9CE, ~CString 0x42048C->0x904290.  ours'
      ~CNetworkWindow calls the compat list dtor ??1?$CList@PAXPAX@@UAE@
      XZ 0x410BEA->0x46B680 on +0xAF4/+0xAD8, same order as the exe's
      inlined CObList_Destruct pair.

Fixture notes
-------------
* Both list dtors write a per-image vtable constant (exe 0x85f9a0,
  ours 0xc4d8a8) -> inline_ok on both sides; the +0xACA byte lane and
  the stub call sites still prove the embedded-window teardown runs
  symmetrically.
* ~CString and the ehvec destruct are COMPARED (not inline_ok): the
  receiver lanes pin all nine standalone CString offsets and the six
  array offsets/strides/counts.  ehvec arg 4 (the element-dtor function
  pointer) is masked -- per-image (exe 0x7A1F00/0x7FCC1A vs ours' ILT
  0x410785/0x42048C).
* m_pServiceProviderConnections entries are planted as receiver-
  INTERNAL pseudo-pointers (this+0x100+0x40*i) so the operator-delete
  args normalize to ('this', off) lanes on both sides; the pointee
  cells stay zero and nobody writes them.
* Every CString/CObList arrives zeroed (empty), so the dtor stubs need
  no writes; m_nServiceProvider stays 0 (SERV_PROV_NULL) in every set --
  planting non-0 would walk the ADR-removed DirectPlay arm, which is a
  documented divergence, not a bug.
* FLIP: no stub ret is consumed anywhere in this callee (eax is
  discarded at every call site), so the flips are input-driven per the
  c79e550 precedent: 'no-conn' (OnCloseSession record 1->0) and 'conn4'
  (five -> four operator delete records), proven with --verbose counts.
"""

from pathlib import Path

import layout

_EXE_OFFS = {
    'conn_est': 0x6E0,  # m_bConnectionEstablished
    'spc': 0x24,        # m_pServiceProviderConnections[5]
    'nsp': 0x1C,        # m_nServiceProvider (SERV_PROV_NULL)
}

CASE = {
    'name': 'cnetwork-dtor',
    'short': '~CNetwork',
    'exe': 0x7A4440,
    'ours': ('map', '??1CNetwork@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': (),
    'field_mapped': False,
    'extra': {
        'close_ours': ('map', '?OnCloseSession@CNetwork@@QAEXXZ'),
        'del3_ours': ('map', '??3@YAXPAX@Z'),
        'delcs_ours': ('map', '?DeleteCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'ehvec_ours': ('map', '??_M@YGXPAXIIP6EX0@Z@Z'),
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'listdtor_ours': ('map', '??1?$CList@PAXPAX@@UAE@XZ'),
    },
    'returns': 'void',
}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'orig':
        offs = dict(_EXE_OFFS)
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {
            'conn_est': layout.nested_offset(pdb, 'CNetwork', ('m_bConnectionEstablished',)),
            'spc': layout.nested_offset(pdb, 'CNetwork', ('m_pServiceProviderConnections',)),
            'nsp': layout.nested_offset(pdb, 'CNetwork', ('m_nServiceProvider',)),
        }
    _OFFS[side] = offs
    return offs


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])  # sizeof(CNetwork); zero-init per side
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    m.uc.mem_write(this + offs['conn_est'], pack('<B', inp['conn_est']))
    for i in range(inp['conns']):
        m.uc.mem_write(this + offs['spc'] + 4 * i,
                       pack('<I', this + 0x100 + 0x40 * i))

    is_orig = side == 'orig'

    # CNetwork::OnCloseSession -- fires iff m_bConnectionEstablished.
    m.add_stub({
        'name': 'CNetwork::OnCloseSession()',
        'kind': 'code',
        'addr': 0x7A5A60 if is_orig else addrs['close_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })

    # operator delete(void*) -- the five connection objects.  Both sides
    # cdecl pop 0 (exe 0x7FC984 is `pop ecx; ret` around free).
    m.add_stub({
        'name': 'operator delete(void*)',
        'kind': 'code',
        'addr': 0x7FC984 if is_orig else addrs['del3_ours'],
        'conv': 'cdecl',
        'nargs': 1,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })

    # DeleteCriticalSection(&field_F6A) then (&field_F52) -- receiver CS
    # offsets are the proof, so COMPARED.  exe imports through the IAT
    # (stdcall pop 4); ours is a statically linked cdecl wrapper.
    m.add_stub({
        'name': 'DeleteCriticalSection',
        'kind': 'iat' if is_orig else 'code',
        'addr': 0x8472D0 if is_orig else addrs['delcs_ours'],
        'conv': 'stdcall' if is_orig else 'cdecl',
        'nargs': 1,
        'pop': 4 if is_orig else 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })

    # Embedded m_SystemWindow teardown: exe inlines ~CNetworkWindow as
    # the +0xACA byte store + two CObList_Destruct calls; ours calls the
    # real ??1CNetworkWindow (same byte lane) which calls the compat
    # list dtor twice.  Both list dtors store a per-image vtable
    # constant -> inline_ok on both sides.
    m.add_stub({
        'name': 'oblist destruct',
        'kind': 'code',
        'addr': 0x7FB298 if is_orig else addrs['listdtor_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'inline_ok': True,
        'default': {'ret': 0},
    })

    # ??_M eh vector destruct (ptr, size, count, dtor) -- the six member
    # arrays; the element-dtor pointer is per-image, mask it.
    m.add_stub({
        'name': 'eh vector destruct',
        'kind': 'code',
        'addr': 0x7E78DE if is_orig else addrs['ehvec_ours'],
        'conv': 'stdcall',
        'nargs': 4,
        'pop': 16,
        'arg_masks': [None, None, None, 0],
        'default': {'ret': 0},
    })

    # ~CString -- nine standalone members; receivers pin their offsets.
    # Empty strings: nothing to free, stub needs no writes.
    m.add_stub({
        'name': '~CString',
        'kind': 'code',
        'addr': 0x7FCC1A if is_orig else addrs['csdtor_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })

    return m


SET_LIST = [
    {'key': 'base', 'conn_est': 1, 'conns': 5},
    {'key': 'no-conn', 'conn_est': 0, 'conns': 5},  # FLIP: OnCloseSession record 1->0
    {'key': 'conn4', 'conn_est': 1, 'conns': 4},    # FLIP: operator delete records 5->4
    {'key': 'bare', 'conn_est': 0, 'conns': 0},     # degenerate: member tail only
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}
