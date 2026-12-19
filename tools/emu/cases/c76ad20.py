"""0x76AD20 CSpawn::GetSpawnPointIndex() (thiscall, 137B) vs ours.

Three arms over mPointSelectMode (exe [this+0x106], ours layout-identical
pack(2) CSpawn):
  mode 0 (RANDOM_SEQUENTIAL): count==0 -> 0 early; else rand() % count
      (exe calls CRT thunk 0x7E8160; ours calls iwd2r_rand -- the compat
      rand() #define -- stubbed identically as 'rand', cdecl, per-set ret).
      The random-zero set also probes arm order: the stub only fires when
      count != 0 on both sides.
  mode 2 (INDEXED_SEQUENTIAL): CGameAIBase::GetGlobalVariable(scope, label,
      0) -> CVariable*, index = m_intValue ([+0x28]); if SpawnFlags &
      SPAWN_INC_POINT_INDEX (0x400000) the var is incremented in place;
      value = index % count.  GetGlobalVariable stubbed both sides
      (c76b160 precedent -- the real walk needs the global-var tables)
      returning a planted CVariable block; the SPAWN_INC_POINT_INDEX
      writeback lands in the kept heap lane and is compared.
  default (SEQUENTIAL): value = mSequentialStartValue++; if the new value
      > count-1 reset to 0 -- the this-window write is compared.

Count = mSpawnPointArray embedded at +0xDE, m_nSize at +8 = exe 0xE6
(planted; array itself stays empty -- no deref on these arms).
"""
import struct

CASE = {
    'name': 'CSpawn::GetSpawnPointIndex', 'short': 'GetSpawnPointIndex',
    'exe': 0x76AD20,
    'ours': ('map', '?GetSpawnPointIndex@CSpawn@@QAEHXZ'),
    'convention': 'thiscall', 'this_class': 'CSpawn',
    'this_size': 0x142,
    'members': ('mPointSelectMode', 'SpawnFlags', 'pPointIndexScope',
                'pPointIndexLabel', 'mSequentialStartValue'),
    'field_mapped': True, 'returns': 'u32',
    'extra': {
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'ggv_orig': 0x4686C0,
        'ggv_ours': ('map', '?GetGlobalVariable@CGameAIBase@@SAPAVCVariable@@ABVCString@@0H@Z'),
    },
}

SETS = {
    'random':         {'mode': 0, 'count': 10, 'randret': 12345},
    'random-zero':    {'mode': 0, 'count': 0, 'randret': 12345},
    'indexed-inc':    {'mode': 2, 'count': 4, 'idx': 7, 'flags': 0x400000},
    'indexed-noinc':  {'mode': 2, 'count': 4, 'idx': 9, 'flags': 0},
    'sequential':     {'mode': 1, 'count': 5, 'start': 3},
    'sequential-wrap': {'mode': 1, 'count': 5, 'start': 4},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    varblk = blk_alloc(0x40)
    lblblk = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    import layout
    from pathlib import Path
    pdb = Path(pe.path).with_suffix('.pdb')
    off = ctx['off'][side]
    if side == 'orig':
        off_count = 0xE6                 # mSpawnPointArray.m_nSize
        off_int = 0x28                   # CVariable::m_intValue
    else:
        off_count = layout.nested_offset(
            pdb, 'CSpawn', ('mSpawnPointArray', 'm_nSize'))
        off_int = layout.our_offsets(pdb, 'CVariable')['m_intValue'][0]

    m.uc.mem_write(this + off['mPointSelectMode'],
                   struct.pack('<i', inp['mode']))
    m.uc.mem_write(this + off['SpawnFlags'],
                   struct.pack('<i', inp.get('flags', 0)))
    m.uc.mem_write(this + off['pPointIndexScope'], struct.pack('<I', lblblk))
    m.uc.mem_write(this + off['pPointIndexLabel'],
                   struct.pack('<I', lblblk + 8))
    m.uc.mem_write(this + off['mSequentialStartValue'],
                   struct.pack('<i', inp.get('start', 0)))
    m.uc.mem_write(this + off_count, struct.pack('<i', inp['count']))
    m.uc.mem_write(varblk + off_int,
                   struct.pack('<i', inp.get('idx', 0)))

    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp.get('randret', 0)}})
    m.add_stub({'name': 'CGameAIBase::GetGlobalVariable', 'kind': 'code',
                'addr': addrs['ggv_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [0, 0, 0],
                'default': {'ret': varblk}})
    return m
