"""CResCache::IsCacheSpaceAvailable (exe 0x78CF40).

1 only when GetUnusedSize, the room the cache may still take, is exactly m_nAvailableCacheSize.
The callee (it asks Windows for the free disk space) is stubbed; its answer decides.

The original:

  0x78CF40  push esi
  0x78CF41  mov esi,ecx
  0x78CF43  call 0x78cf60
  0x78CF48  mov edx,[esi+0x120]
  0x78CF4E  xor ecx,ecx
  0x78CF50  cmp eax,edx
  0x78CF52  pop esi
  0x78CF53  sete cl
  0x78CF56  mov eax,ecx
  0x78CF58  ret
"""

CASE = {
    'name': 'CResCache::IsCacheSpaceAvailable',
    'short': 'CResCache::IsCacheSpaceAvailable',
    'exe': 0x78CF40,
    'ours': ('map', '?IsCacheSpaceAvailable@CResCache@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCache',
    'this_size': 0x128,
    'members': (),
    'field_mapped': False,
    'stubs': (('CResCache::GetUnusedSize', 'unused', 0),),
    'extra': {
        'unused_orig': 0x78CF60,
        'unused_ours': ('map', '?GetUnusedSize@CResCache@@QAEHXZ'),
    },
    'returns': 'u32',
}

SETS = {
    'full-room': {'mem': {'m_nAvailableCacheSize': 67108864, 'm_nCacheSize': 67108865},
                  'ret': {'CResCache::GetUnusedSize': 67108864}},
    'less-room': {'mem': {'m_nAvailableCacheSize': 67108864, 'm_nCacheSize': 67108865},
                  'ret': {'CResCache::GetUnusedSize': 67108863}},
    'more-room': {'mem': {'m_nAvailableCacheSize': 67108864, 'm_nCacheSize': 67108865},
                  'ret': {'CResCache::GetUnusedSize': 67108865}},
    'zero': {'mem': {'m_nAvailableCacheSize': 0, 'm_nCacheSize': 1},
             'ret': {'CResCache::GetUnusedSize': 0}},
    'high-bit': {'mem': {'m_nAvailableCacheSize': 4294967295, 'm_nCacheSize': 4294967296},
                 'ret': {'CResCache::GetUnusedSize': 4294967295}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
