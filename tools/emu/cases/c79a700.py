"""0x79A700 CVidMode::SetPointer(pVidCell, CResRef byval, bAnimating, nNumber) vs ours.

exe decode (0x79A700, thiscall ret 0x14; 5 stack dwords = pVidCell,
8-byte CResRef by value, BOOL bAnimating, INT nPointerNumber):
- CSingleLock lock(&m_csRenderPointer /* this+0x28 */, FALSE): exe
  calls the unVC6 helpers DIRECTLY -- ctor 0x7E6CBB (nargs 2, callee
  pop 8), Lock 0x7E6CE2 (nargs 1, pop 4), Unlock 0x7E6CF7 (nargs 0,
  pop 0) at 0x79A726/0x79A739/0x79A7A5/0x79A7B6/0x79A7EB/0x79A7FC.
  ours holds a CSingleLock over the embedded m_csRenderPointer and
  dispatches Lock/Unlock through the sync object's VTABLE
  ([eax+4]=Lock, [eax+8]=Unlock; c5c9300 precedent), so both sides
  get a fake vtable planted AT this+m_csRenderPointer (offset probed
  live on ours; frozen 0x28 from the exe disasm on the exe side --
  the offsets agree) with shim lock/unlock hooks on STUB_PAGE
  (ours-only; the exe-side plant is inert).  Every lock helper is
  inline_ok on both sides: the lock is plumbing, not the contract.
- pVidCell->SetResRef(cResRef, FALSE, TRUE, TRUE): exe INLINES it
  (CResCell::SetResRef 0x4428A0 on this+0xA4 and CResBAH::SetResRef
  0x442990 on this+0xB4 as real calls at 0x79A751/0x79A765, then the
  pRes check + m_bCacheHeader/m_bDoubleSize stores inline);
  ours calls real
  ?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z, stubbed inline_ok on
  the ours side (its internals are CVidCell's own verified row, not
  this wrapper's contract).  The exe's inlined stores into the
  pvidcell/pres scratch blocks land in the 'other' region, which the
  final-state lane never replays, so the stub asymmetry cannot mask
  a SetPointer-side difference: what is measured is the pRes NULL
  branch (ours reads the same [pvidcell+pRes] dword the exe reads at
  [esi+0xA8] -- offsets probed equal), the FALSE early return with
  this-fields untouched, and the success stores.
- success 0x79A7D0: [this+0x8E]=cl (m_bPointerAnimating, byte),
  [this+8]=eax (m_nPointerNumber), [this+0x8A]=esi
  (m_pPointerVidCell), Unlock, ret 1; pRes NULL -> Unlock x2, ret 0.
Sets cover the default success, the NULL-pRes early FALSE with
sentinel fields proving untouched-ness, a high-byte bAnimating, a
negative nPointerNumber, an all-zero success, and the pRes-nonzero
arm whose operator== 0x78ABB0 stub returns TRUE so the exe's
m_bCacheHeader byte store fires (still invisible to final state --
scratch blocks are 'other').
"""

import struct
from struct import pack

CASE = {
    'name': 'CVidMode::SetPointer',
    'short': 'c79a700',
    'exe': 0x79A700,
    'ours': '?SetPointer@CVidMode@@UAEHPAVCVidCell@@VCResRef@@EH@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xB0,     # covers vtable +0, m_nPointerNumber +8,
                           # m_csRenderPointer +0x28 (32 bytes),
                           # m_pPointerVidCell +0x8A, m_bPointerAnimating +0x8E
    'members': (),         # offsets read via layout in build; exe frozen below
    'field_mapped': False, # exe offsets frozen; ours via layout
    'extra': {
        # exe-side real callees (all stubbed inline_ok)
        'slctor_orig': 0x7E6CBB,
        'sllock_orig': 0x7E6CE2,
        'slunlock_orig': 0x7E6CF7,
        'crcell_orig': 0x4428A0,
        'crbah_orig': 0x442990,
        'crref_eq_orig': 0x78ABB0,
        # ours-side real callee (stubbed inline_ok)
        'setresref_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
    },
    'returns': 'u32',
}

_OFFS = {}

# exe CVidMode/CVidCell offsets, frozen from the 0x79A700 disassembly
# (ours-side literals are banned; ours reads them from the build PDB).
_EXE_OFFS = {
    'cs': 0x28,            # m_csRenderPointer (CRITICAL_SECTION, 32 bytes)
    'nnum': 0x8,           # m_nPointerNumber
    'pvc': 0x8A,           # m_pPointerVidCell
    'panim': 0x8E,         # m_bPointerAnimating (1 byte)
    'pres': 0xA8,          # CVidCell::pRes
}

VIDCELL_SZ = 0xE0         # exe sizeof 0xDA; the inlined m_bDoubleSize
                          # dword store ends exactly at +0xDA
PRES_SZ = 0x90            # exe writes the m_bCacheHeader byte at +0x7E


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vm = layout.our_offsets(pdb, 'CVidMode')
        vc = layout.our_offsets(pdb, 'CVidCell')
        off = {'cs': vm['m_csRenderPointer'][0],
               'nnum': vm['m_nPointerNumber'][0],
               'pvc': vm['m_pPointerVidCell'][0],
               'panim': vm['m_bPointerAnimating'][0],
               'pres': vc['pRes'][0]}
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    cpv = blk_alloc(VIDCELL_SZ)
    crr = blk_alloc(8)
    cab = blk_alloc(4)
    cnn = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pVidCell', cpv, 4, 'val'),
                 ('resref_lo', crr, 4, 'val'),
                 ('resref_hi', crr + 4, 4, 'val'),
                 ('bAnimating', cab, 4, 'val'),
                 ('nPointerNumber', cnn, 4, 'val')])
    m.uc.mem_write(cpv, pack('<I', cpv))                 # the pushed VALUE
    m.uc.mem_write(crr, pack('<Q', 0x4546474841424344))  # junk, != DAT_008c5cf8
    m.uc.mem_write(cab, pack('<I', inp['panim']))
    m.uc.mem_write(cnn, pack('<i', inp['nnum']))

    # this-field sentinels: the NULL-pRes arm must leave them untouched
    # on both sides, so seed non-zero garbage at each target field.
    for key, val in (('panim', 0xA5), ('nnum', 0x11111111),
                     ('pvc', 0x33333333)):
        size = 1 if key == 'panim' else 4
        m.uc.mem_write(this + off[key], (val & ((1 << (size * 8)) - 1))
                       .to_bytes(size, 'little'))

    # scratch CVidCell: pRes per set (0 seeds the early-FALSE arm);
    # pres scratch the exe's inlined tail can write a cache-header byte
    # into ('other' region, not replayed into final state).
    pres = blk_alloc(PRES_SZ)
    m.uc.mem_write(cpv + off['pres'],
                   pack('<I', pres if inp['pres'] else 0))

    # fake sync-object vtable AT the embedded critical section: ours'
    # CSingleLock dispatches Lock/Unlock through [eax+4]/[eax+8] where
    # eax = &m_csRenderPointer (c5c9300 precedent).  Same plant on both
    # sides (setup writes bypass the record); only ours ever fetches it.
    mcsvt = blk_alloc(16)
    lockv = STUB_PAGE + 0x400
    unlockv = STUB_PAGE + 0x410
    m.uc.mem_write(this + off['cs'], pack('<I', mcsvt))
    m.uc.mem_write(mcsvt + 4, pack('<I', lockv))
    m.uc.mem_write(mcsvt + 8, pack('<I', unlockv))

    # -- stubs -------------------------------------------------------------
    # exe: VC6-uninlined lock helpers, called DIRECTLY (0x79A726 etc.)
    for spec in (
        {'name': 'CSingleLock::CSingleLock', 'addr': addrs['slctor_orig'],
         'conv': 'thiscall', 'nargs': 2, 'pop': 8},
        {'name': 'CSingleLock::Lock', 'addr': addrs['sllock_orig'],
         'conv': 'thiscall', 'nargs': 1, 'pop': 4},
        {'name': 'CSingleLock::Unlock', 'addr': addrs['slunlock_orig'],
         'conv': 'thiscall', 'nargs': 0, 'pop': 0},
        # exe's inlined SetResRef helpers (this+0xA4 / this+0xB4 bases)
        {'name': 'CResCell::SetResRef', 'addr': addrs['crcell_orig'],
         'conv': 'thiscall', 'nargs': 3, 'pop': 12},
        {'name': 'CResBAH::SetResRef', 'addr': addrs['crbah_orig'],
         'conv': 'thiscall', 'nargs': 3, 'pop': 12},
        # CResRef operator== against DAT_008c5cf8 (resref junk -> FALSE;
        # opret=1 set exercises the TRUE byte store)
        {'name': 'CResRef::operator==', 'addr': addrs['crref_eq_orig'],
         'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'default': {'ret': inp['opret']}},
    ):
        m.add_stub(dict(spec, kind='func', inline_ok=True,
                        **({'default': {'ret': 0}} if 'default' not in spec
                           else {})))

    if side == 'ours':
        # ours' real CVidCell::SetResRef call, stubbed: internals are
        # CVidCell's own row, not this wrapper's contract.
        m.add_stub({
            'name': 'CVidCell::SetResRef', 'kind': 'func',
            'addr': addrs['setresref_ours'], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16, 'inline_ok': True,
            'default': {'ret': 0},
        })
        # shim sync-object Lock/Unlock behind the fake vtable; Lock
        # rets 1 (acquired) so ours' exits and dtor run the Unlock
        # vcall; Unlock rets 0.  Both inline_ok.
        m.add_stub({
            'name': 'SyncObject::Lock', 'kind': 'code', 'addr': lockv,
            'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'inline_ok': True,
            'default': {'ret': 1},
        })
        m.add_stub({
            'name': 'SyncObject::Unlock', 'kind': 'code', 'addr': unlockv,
            'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
            'default': {'ret': 0},
        })
    return m


_SETS_BASE = {
    'panim': 1,
    'nnum': 7,
    'pres': 1,              # nonzero -> success path
    'opret': 0,             # operator== stub result
}

SETS = {
    'set1-success-default':   dict(_SETS_BASE),
    'set2-null-early-false':  dict(_SETS_BASE, pres=0),
    'set3-flag-high-byte':    dict(_SETS_BASE, panim=0x80),
    'set4-neg-number':        dict(_SETS_BASE, nnum=-1),
    'set5-success-zero':      dict(_SETS_BASE, panim=0, nnum=0),
    'set6-cacheflag-true':    dict(_SETS_BASE, opret=1),
}
