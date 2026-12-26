"""0x557E90 CRainStorm::UnInitialize -- lock, guarded delete[], density 0.

exe 0x557E90 (thiscall, void):
  * CSingleLock_Construct(lock, &m_cCriticalSection [this+0x18], FALSE)
    (0x7E6CBB, real; reads the crit's vtable/handle from the fixture)
  * CSingleLock_Lock(lock, INFINITE) (0x7E6CE2): virtual Lock on the
    crit's vtable slot +0x0C -> CCriticalSection::Lock 0x4296F0, which
    pushes &crit+8 and calls EnterCriticalSection
  * if (m_pRainDrops != NULL):
      __vector_delete(drops, 0x2e, [drops-4], 0x557FB0) 0x7E78DE
      operator delete(cookie base = drops-4) 0x7FC984
      m_pRainDrops = NULL
  * m_nCurrentDensity (WORD at +4) = 0
  * CSingleLock_Unlock(lock) (0x7E6CF7): virtual Unlock slot +0x14 ->
    0x429710 (LeaveCriticalSection); the trailing dtor helper sees
    m_bLocked cleared and makes no second vcall

Ours (UnInitialize@CRainStorm 0x8505E0): the compiler inlines the
CSingleLock wrapper away and calls the CCriticalSection virtuals directly:
Lock slot +4 -> ?Lock@CCriticalSection@@UAEHI@Z (0x497C20) with timeout
-1; then the same guarded delete[] (??_V@YAXPAX@Z 0xB9CFF3) and the
m_pRainDrops / density zero stores; explicit Unlock slot +8 ->
?Unlock@CCriticalSection@@UAEHXZ (0x497DE0), destructor check sees the
lock cleared.

Stubs:
  * CCriticalSection::Lock (thiscall nargs=1 timeout, pop=4, ret 1) and
    Unlock (thiscall nargs=0, pop=0, ret 1) on BOTH sides, receiver =
    this+0x18 same address; these intercept exe's real vtable slots
    0x4296F0/0x429710 and ours' real ?Lock/?Unlock, so no std::mutex /
    CRITICAL_SECTION internals run.
  * exe's real kernel32 EnterCriticalSection/LeaveCriticalSection IAT
    slots are never reached (the stubs replace the virtuals).
  * exe __vector_delete helper is the compared "operator delete[]" call
    (arg0 = data pointer, pop=16); exe cookie operator delete and ours'
    operator delete[] map to the same name on the same data pointer.
  * the exe CSingleLock helper functions 0x7E6CBB/0x7E6CE2/0x7E6CF7 run
    real (their stack writes are dropped); ours inlined them, so they do
    not appear in the compared call stream.

Fixture plants the crit vtable at this+0x18 (exe 0x848218, ours
??_7CCriticalSection@@6B@ resolved from the map), the array cookie and
data pointer, and the starting density.  Sets: drops present, drops NULL,
drops present with density 0.

Returns 'void'.
"""

import struct

CASE = {
    'name': 'CRainStorm::UnInitialize',
    'short': 'CRainStorm::UnInitialize',
    'exe': 0x557E90,
    'ours': ('map', '?UnInitialize@CRainStorm@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {
        'helper_orig': 0x7E78DE,
        'del_orig': 0x7FC984,
        'delarr_ours': ('map', '??_V@YAXPAX@Z'),
        'lock_orig': 0x4296F0,
        'lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'unlock_orig': 0x429710,
        'unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        'critvt_orig': 0x848218,
        'critvt_ours': ('map', '??_7CCriticalSection@@6B@'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    raw = blk_alloc(0x108)
    drops = raw + 4
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp['drops']:
        m.uc.mem_write(raw, struct.pack('<I', 250))    # array cookie count
        m.set_this(0, struct.pack('<I', drops))
    m.set_this(4, struct.pack('<H', inp['density'] & 0xFFFF))
    m.set_this(0x18, struct.pack('<I', addrs['critvt_' + side]))
    m.set_this(0x1c, struct.pack('<I', 0))

    m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                'addr': addrs['lock_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                'addr': addrs['unlock_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    if side == 'orig':
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['helper_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 16, 'action': 'free'})
        m.add_stub({'name': 'operator delete(cookie)', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delarr_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    'set1-drops-present': dict(drops=True, density=150),
    'set2-drops-null': dict(drops=False, density=250),
    'set3-drops-present-density0': dict(drops=True, density=0),
}
