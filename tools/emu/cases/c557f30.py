"""0x557F30 CSnowStorm::~CSnowStorm -- guarded delete[] plus the
CCriticalSection member destructor (snow twin of 0x5579B0).

exe 0x557F30 (thiscall, void):
  * if (m_pSnowFlakes [+0] != NULL):
      count = [m_pSnowFlakes-4] (array cookie)
      __vector_delete(m_pSnowFlakes, elem size 0x36, count,
                      element dtor 0x557FB0) 0x7E78DE
      operator delete(cookie base) 0x7FC984
  * CCriticalSection at this+0x16 (pack(2) snow layout): vtable 0x848218,
    DeleteCriticalSection IAT 0x8472D0 on &crit+8, then 0x7E6C89

Ours (??1CSnowStorm@@QAE@XZ, 0x84DE50):
  * if (m_pSnowFlakes != NULL) operator delete[] (0xB9CFF3)
  * CCriticalSection at this+0x16: vtable 0xC4B678, sized operator
    delete(m_pvMutex [+0x1a], 0x30) (0xB9C163)

Same stub alignment as the rain dtor: exe __vector_delete helper is the
compared "operator delete[]" call (arg0 = data pointer, pop=16 ret 0x10),
exe cookie operator delete + critical-section teardown and ours sized
delete of m_pvMutex are inline_ok hidden, and the own-image vptr store at
this+0x16 is normalized by vptr_norm.

Sets: flakes present and NULL.

Returns 'void'.
"""

import struct

CASE = {
    'name': 'CSnowStorm::~CSnowStorm',
    'short': 'CSnowStorm::dtor',
    'exe': 0x557F30,
    'ours': ('map', '??1CSnowStorm@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'helper_orig': 0x7E78DE,
        'del_orig': 0x7FC984,
        'dcs_iat': 0x8472D0,
        'sync_orig': 0x7E6C89,
        'delarr_ours': ('map', '??_V@YAXPAX@Z'),
        'delsz_ours': ('map', '??3@YAXPAXI@Z'),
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
    m.set_this(0x1a, struct.pack('<I', raw if inp['mutex'] else 0))

    if side == 'orig':
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['helper_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 16, 'action': 'free'})
        m.add_stub({'name': 'operator delete(cookie)', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['dcs_iat'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CSyncObject::~CSyncObject', 'kind': 'code',
                    'addr': addrs['sync_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delarr_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
        m.add_stub({'name': 'operator delete(handle,size)', 'kind': 'code',
                    'addr': addrs['delsz_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    return m


SETS = {
    'set1-flakes-present': dict(flakes=True, density=150, mutex=True),
    'set2-flakes-null': dict(flakes=False, density=250, mutex=False),
}
