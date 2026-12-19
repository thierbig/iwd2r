"""Case 0x4CE180 -- CGameTrigger::CompressTime(DWORD deltaTime).

Exe disasm 0x4CE180-0x4CE1B9:
  if (m_triggerType [+0x598] == 0):
      esi = (int)(short)m_drawPoly [+0x626]      ; movswl
      if ((DWORD)esi < deltaTime) m_drawPoly = 0
      else m_drawPoly = (short)(m_drawPoly - deltaTime)
  return TRUE (al=1, ret 4)
Ours src/CGameTrigger.cpp:293 has the same unsigned compare over the
sign-extended SHORT. Sets cover type!=0 (no write), subtract/clamp edges,
zero, and negative m_drawPoly sign-extension; returns 'u8' pins AL.
"""
import struct

CASE = {
    'name': 'CGameTrigger::CompressTime',
    'short': 'CGameTrigger::CompressTime',
    'exe': 0x4CE180,
    'ours': '?CompressTime@CGameTrigger@@UAEEI@Z',
    'convention': 'thiscall',
    'this_class': 'CGameTrigger',
    'this_size': 0x648,
    'members': ('m_triggerType', 'm_drawPoly'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    dt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('deltaTime', dt, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_triggerType'],
               struct.pack('<H', inp['type'] & 0xFFFF))
    m.set_this(off['m_drawPoly'],
               struct.pack('<H', inp['draw'] & 0xFFFF))
    m.set_arg('deltaTime', 0, struct.pack('<I', inp['dt'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'type1-nowrite': dict(type=1, draw=0x1234, dt=10),
    'type2-nowrite': dict(type=2, draw=0x1234, dt=0),
    'typeffff-nowrite': dict(type=0xFFFF, draw=0x0000, dt=1),
    'type0-sub': dict(type=0, draw=1000, dt=400),
    'type0-same': dict(type=0, draw=1000, dt=1000),
    'type0-dt-zero': dict(type=0, draw=1000, dt=0),
    'type0-clamp-one': dict(type=0, draw=1000, dt=1001),
    'type0-zero-dt-one': dict(type=0, draw=0, dt=1),
    'type0-zero-dt-zero': dict(type=0, draw=0, dt=0),
    'type0-7fff-8000': dict(type=0, draw=0x7FFF, dt=0x8000),
    'type0-neg-one-dt-one': dict(type=0, draw=0xFFFF, dt=1),
    'type0-min-short-dt-one': dict(type=0, draw=0x8000, dt=1),
    'type0-huge-dt': dict(type=0, draw=100, dt=0xFFFFFFFF),
}
