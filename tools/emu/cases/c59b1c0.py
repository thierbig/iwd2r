"""0x59B1C0 CGameRemoteObjectArray::CleanControlChanges(void) -> BOOL,
differential emu.

Control-change list teardown: lock m_critSect via a CSingleLock (exe
out-of-line helpers CSingleLock_Construct 0x7E6CBB / _Lock 0x7E6CE2 /
_Unlock 0x7E6CF7 -- ours' compat CSingleLock is inline-in-class, so
Lock/Unlock are VIRTUAL dispatches through the CSyncObject vtable of
the CCriticalSection at this+0x66), walk m_pControlsChanged (+8)
zeroing each node's pNext (+0x10) before operator delete, then reset
m_nControlsChanged (+6 word), m_pControlsChanged (+8),
m_pControlsChangedTail (+0xC) and m_nControlsAreaChanged (+0x10
word) to 0, unlock again (dtor), return TRUE.  Both sides emit
exactly ONE Lock and ONE Unlock vcall: the exe's explicit Unlock
(0x7E6CF7) zeroes m_bAcquired so the dtor's second wrapper call
skips the vcall, and ours' inline Unlock clears m_locked the same
way (shape pinned per c405e00; slots +4/+8 ours, +0xC/+0x14 exe).
The exe CSingleLock helpers run NATIVE unstubbed (c405e00
precedent); the Lock/Unlock VCALLS land on shared same-name STUB_PAGE
vstubs fed from a planted fake vtable, one per side (exe full dtor
pair, ours single-dtor layout).  The CSingleLock stack locals sit in
the stack lane, which the verdict drops.

Fixture (per side, deterministic blk order): this 0x86 bytes, fake
vtable blob, four 0x18 control-change nodes.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::CleanControlChanges',
    'short': 'CleanControlChanges(void) -> BOOL',
    'exe': 0x59B1C0,
    'ours': ('map', '?CleanControlChanges@CGameRemoteObjectArray@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x86,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'sdel_orig': 0x7FC984,
        'sdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
}

VT_LOCK = 0x800     # shared CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # shared CSingleLock::Unlock vstub


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        ncc_off = cg['m_nControlsChanged'][0]
        pcc_off = cg['m_pControlsChanged'][0]
        pcct_off = cg['m_pControlsChangedTail'][0]
        ncac_off = cg['m_nControlsAreaChanged'][0]
        cs_off = cg['m_critSect'][0]
        try:
            pnext = layout.nested_offset(
                pdb, 'CGameRemoteObjectArray',
                ('CGameRemoteObjectControlChange', 'pNext'))
            if isinstance(pnext, tuple):
                pnext = pnext[0]
        except Exception:
            pnext = layout.our_offsets(
                pdb, 'CGameRemoteObjectControlChange')['pNext'][0]
    else:
        ncc_off, pcc_off = 6, 8
        pcct_off, ncac_off = 0xC, 0x10
        cs_off = 0x66
        pnext = 0x10

    this = blk_alloc(0x86)
    vtbl = blk_alloc(0x10)
    n0 = blk_alloc(0x18)
    n1 = blk_alloc(0x18)
    n2 = blk_alloc(0x18)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x86, [])

    m.uc.mem_write(this + pcc_off, pack('<I', 0))
    m.uc.mem_write(this + ncc_off, pack('<H', inp['n']))

    if inp['n'] >= 1:
        m.uc.mem_write(this + pcc_off, pack('<I', n0))
        chain = {n0: (1, 0x21, n1), n1: (2, 0x22, n2), n2: (3, 0x23, 0)}
        if inp['n'] == 1:
            chain[n0] = (1, 0x21, 0)
        for a, (opid, ooid, nxt) in chain.items():
            m.uc.mem_write(a, pack('<IIIIII', opid, ooid, opid,
                                   ooid, nxt, 1))

    # fake CSyncObject vtable; vptr into the critSect on both sides.
    # exe full-dtor-pair layout: Lock +0xC, Unlock +0x14 (c405e00);
    # ours single-dtor layout: Lock +4, Unlock +8 (disasm 0x59e2a1 /
    # 0x59e2ec / 0x59e300 of our 0x59e260 build).
    m.uc.mem_write(this + cs_off, pack('<I', vtbl))
    if side == 'orig':
        m.uc.mem_write(vtbl + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(vtbl + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
    else:
        m.uc.mem_write(vtbl + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(vtbl + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))

    m.add_stub({'name': 'sdel_' + side, 'kind': 'code',
                'addr': addrs['sdel_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': True,
                'action': 'free', 'default': {}})
    # shared: the Lock/Unlock VCALLS through the fake vtable hit the
    # same vstub address on both sides (exe wrappers run native above
    # them).  arg_masks zero the this (blob addresses differ per side).
    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    return m


W = dict(n=2)

SETS = {
    # two control changes pending: both nodes freed, all counters reset
    'clean-two': dict(W),
    # one node: head-only walk
    'clean-one': dict(W, n=1),
    # empty list: lock/unlock/reset only, no frees
    'clean-none': dict(W, n=0),
}
