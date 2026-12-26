"""0x558470 CSnowStorm::UnInitialize -- lock, guarded delete[], density 0
(snow twin of 0x557E90).

exe 0x558470 (thiscall, void):
  * CSingleLock_Construct(lock, &m_cCriticalSection [this+0x16], FALSE)
  * CSingleLock_Lock(lock, INFINITE): virtual Lock slot +0x0C ->
    CCriticalSection::Lock 0x4296F0 -> EnterCriticalSection
  * if (m_pSnowFlakes != NULL):
      __vector_delete(flakes, 0x36, [flakes-4], 0x557FB0) 0x7E78DE
      operator delete(cookie base) 0x7FC984
      m_pSnowFlakes = NULL
  * m_nCurrentDensity (WORD +4) = 0
  * CSingleLock_Unlock(lock): virtual Unlock slot +0x14 -> 0x429710

Ours (UnInitialize@CSnowStorm 0x8506B0): identical compiler shape to the
rain body with the crit embed at +0x16: direct virtual Lock
(?Lock@CCriticalSection@@UAEHI@Z), guarded operator delete[]
(??_V@YAXPAX@Z), zero stores, direct virtual Unlock
(?Unlock@CCriticalSection@@UAEHXZ).

Same stubs and fixture contract as 0x557E90, with the crit vtable planted
at this+0x16 (exe 0x848218, ours ??_7CCriticalSection@@6B@).  Sets:
flakes present, flakes NULL, flakes present with density 0.

Returns 'void'.
"""

import struct

CASE = {
    'name': 'CSnowStorm::UnInitialize',
    'short': 'CSnowStorm::UnInitialize',
    'exe': 0x558470,
    'ours': ('map', '?UnInitialize@CSnowStorm@@QAEXXZ'),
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
    flakes = raw + 4
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp['flakes']:
        m.uc.mem_write(raw, struct.pack('<I', 250))    # array cookie count
        m.set_this(0, struct.pack('<I', flakes))
    m.set_this(4, struct.pack('<H', inp['density'] & 0xFFFF))
    m.set_this(0x16, struct.pack('<I', addrs['critvt_' + side]))
    m.set_this(0x1a, struct.pack('<I', 0))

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
    'set1-flakes-present': dict(flakes=True, density=150),
    'set2-flakes-null': dict(flakes=False, density=250),
    'set3-flakes-present-density0': dict(flakes=True, density=0),
}
