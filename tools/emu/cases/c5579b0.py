"""0x5579B0 CRainStorm::~CRainStorm -- guarded delete[] plus the
CCriticalSection member destructor.

exe 0x5579B0 (thiscall, void):
  * if (m_pRainDrops [+0] != NULL):
      count = [m_pRainDrops-4] (MSVC array cookie)
      __vector_delete(m_pRainDrops, elem size 0x2e, count,
                      element dtor 0x557FB0 -> 0x799CA0 ret) 0x7E78DE
      operator delete(cookie base = m_pRainDrops-4) 0x7FC984
  * CCriticalSection at this+0x18: vtable 0x848218, DeleteCriticalSection
    IAT 0x8472D0 on &crit+8, then 0x7E6C89 (closes the handle / CSyncObject
    base dtor)

Ours (??1CRainStorm@@QAE@XZ, 0x84DE10):
  * if (m_pRainDrops != NULL) operator delete[] (??_V@YAXPAX@Z, 0x41425E
    thunk -> 0xB9CFF3)
  * CCriticalSection at this+0x18: stores vtable 0xC4B678 and calls sized
    operator delete(m_pvMutex [+0x1c], 0x30) (??3@YAXPAXI@Z, 0x404B33 ->
    0xB9C163)

Stub alignment:
  * exe __vector_delete helper is stubbed as "operator delete[]" with
    nargs=1 (arg0 = data pointer) and pop=16 (the helper's ret 0x10); its
    4 stack args are (data, 0x2e, count, 0x557FB0).  Ours calls ??_V with
    the same data pointer; the two "operator delete[]" calls compare with
    the identical blk address.
  * exe's subsequent operator delete(cookie base) is inline_ok+hidden:
    exe passes m_pRainDrops-4, ours' delete[] stub already carries the
    element dtor loop and cookie arithmetic.
  * exe DeleteCriticalSection (IAT) and 0x7E6C89, ours sized delete of
    m_pvMutex are inline_ok+hidden: they are the two implementations'
    critical-section teardown shapes.
  * the critical-section vptr store at this+0x18 is own-image on both
    sides (0x848218 vs 0xC4B678), normalized by vptr_norm.

The array fixture is a 4-byte cookie block followed by the data pointer
([cookie-ptr-4] reads the planted count).  Sets: drops present and NULL,
pinning the guarded delete[] branch.

Returns 'void'.
"""

import struct

CASE = {
    'name': 'CRainStorm::~CRainStorm',
    'short': 'CRainStorm::dtor',
    'exe': 0x5579B0,
    'ours': ('map', '??1CRainStorm@@QAE@XZ'),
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
    drops = raw + 4
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp['drops']:
        m.uc.mem_write(raw, struct.pack('<I', 250))    # array cookie count
        m.set_this(0, struct.pack('<I', drops))
    m.set_this(4, struct.pack('<H', inp['density'] & 0xFFFF))
    m.set_this(0x18, struct.pack('<I', addrs['critvt_' + side]))
    m.set_this(0x1c, struct.pack('<I', raw if inp['mutex'] else 0))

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
    'set1-drops-present': dict(drops=True, density=150, mutex=True),
    'set2-drops-null': dict(drops=False, density=250, mutex=False),
}
