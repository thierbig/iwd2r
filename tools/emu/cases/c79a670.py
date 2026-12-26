"""0x79A670 CVidMode::SetPointer(pVidCell, bAnimating, nPointerNumber) vs ours.

exe decode (0x79A670, thiscall ret 0xc; 3 stack dwords = CVidCell*,
BYTE bAnimating, INT nPointerNumber): straight-line, no early-out:
- CSingleLock lock(&m_csRenderPointer /* this+0x28 */, FALSE): exe
  calls the unVC6 helpers DIRECTLY -- ctor 0x7E6CBB (push 0; this =
  local at esp+8; pcs = esi+0x28) at 0x79a695, Lock(INFINITE = push -1)
  0x7E6CE2 at 0x79a6a8, explicit Unlock 0x7E6CF7 at 0x79a6cc, then the
  scope-exit dtor path stores 0xffffffff at 0x79a6d5 and calls Unlock
  0x7E6CF7 again at 0x79a6dd.  ours holds a CSingleLock over the
  embedded m_csRenderPointer and dispatches Lock/Unlock through the
  sync object's VTABLE ([eax+4]=Lock, [eax+8]=Unlock; c5c9300
  precedent), so both sides get a fake vtable planted AT
  this+m_csRenderPointer (ours offset via layout; exe frozen 0x28)
  with shim lock/unlock hooks on STUB_PAGE (ours-only; the exe-side
  plant is inert).  Every lock helper is inline_ok on both sides: the
  lock is plumbing, not the contract (same shape as c79a700's 5-arg
  sibling minus the SetResRef arms -- this 3-arg overload never
  touches the CVidCell).
- arg reads / member stores (0x79a6ad..0x79a6c6): [this+8] =
  nPointerNumber (dword), [this+0x8a] = pVidCell (the pushed token),
  [this+0x8e] = bAnimating low byte; Unlock x2; `mov eax,1` 0x79a6e6;
  `ret 0xc` 0x79a6f6.
Fixture: sentinel seeds at all three target fields (every set takes
the success path, so all three must be overwritten identically); the
pVidCell argument is a planted token whose value lands verbatim in
m_pPointerVidCell.  Returns 'u32' (the TRUE).
Sets cover the default success, a high-byte bAnimating, a negative
nPointerNumber, an all-zero success, and a byte-truncation set
(0xAB stores its low byte; the full nPointerNumber dword survives).
"""

from struct import pack

CASE = {
    'name': 'CVidMode::SetPointer(3-arg)',
    'short': 'c79a670',
    'exe': 0x79A670,
    'ours': '?SetPointer@CVidMode@@UAEHPAVCVidCell@@EH@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xB0,     # covers vtable +0, m_nPointerNumber +8,
                           # m_csRenderPointer +0x28 (32 bytes),
                           # m_pPointerVidCell +0x8A, m_bPointerAnimating +0x8E
    'members': (),         # offsets read via layout in build; exe frozen below
    'field_mapped': False,
    'extra': {
        # exe-side real callees (all stubbed inline_ok)
        'slctor_orig': 0x7E6CBB,
        'sllock_orig': 0x7E6CE2,
        'slunlock_orig': 0x7E6CF7,
    },
    'returns': 'u32',
}

_OFFS = {}

# exe CVidMode offsets, frozen from the 0x79A670 disassembly
# (ours-side literals are banned; ours reads them from the build PDB).
_EXE_OFFS = {
    'cs': 0x28,            # m_csRenderPointer (CRITICAL_SECTION, 32 bytes)
    'nnum': 0x8,           # m_nPointerNumber
    'pvc': 0x8A,           # m_pPointerVidCell
    'panim': 0x8E,         # m_bPointerAnimating (1 byte)
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vm = layout.our_offsets(pdb, 'CVidMode')
        off = {'cs': vm['m_csRenderPointer'][0],
               'nnum': vm['m_nPointerNumber'][0],
               'pvc': vm['m_pPointerVidCell'][0],
               'panim': vm['m_bPointerAnimating'][0]}
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cpv = blk_alloc(4)
    cab = blk_alloc(4)
    cnn = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pVidCell', cpv, 4, 'val'),
                 ('bAnimating', cab, 4, 'val'),
                 ('nPointerNumber', cnn, 4, 'val')])
    m.uc.mem_write(cpv, pack('<I', cpv))                 # the pushed VALUE
    m.uc.mem_write(cab, pack('<I', inp['panim']))
    m.uc.mem_write(cnn, pack('<i', inp['nnum']))

    # this-field sentinels: the success stores must overwrite all three
    # identically on both sides, so seed non-zero garbage at each field.
    for key, val in (('panim', 0xA5), ('nnum', 0x11111111),
                     ('pvc', 0x33333333)):
        bsize = 1 if key == 'panim' else 4
        m.uc.mem_write(this + off[key],
                       (val & ((1 << (bsize * 8)) - 1)).to_bytes(bsize, 'little'))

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
    # exe: VC6-uninlined lock helpers, called DIRECTLY (0x79a695 etc.)
    for spec in (
        {'name': 'CSingleLock::CSingleLock', 'addr': addrs['slctor_orig'],
         'conv': 'thiscall', 'nargs': 2, 'pop': 8},
        {'name': 'CSingleLock::Lock', 'addr': addrs['sllock_orig'],
         'conv': 'thiscall', 'nargs': 1, 'pop': 4},
        {'name': 'CSingleLock::Unlock', 'addr': addrs['slunlock_orig'],
         'conv': 'thiscall', 'nargs': 0, 'pop': 0},
    ):
        m.add_stub(dict(spec, kind='func', inline_ok=True,
                        default={'ret': 0}))

    if side == 'ours':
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
}

SETS = {
    'set1-success-default':  dict(_SETS_BASE),
    'set2-flag-high-byte':   dict(_SETS_BASE, panim=0x80),
    'set3-neg-number':       dict(_SETS_BASE, nnum=-1),
    'set4-success-zero':     dict(_SETS_BASE, panim=0, nnum=0),
    'set5-byte-truncation':  dict(_SETS_BASE, panim=0xAB, nnum=0x12345678),
}
