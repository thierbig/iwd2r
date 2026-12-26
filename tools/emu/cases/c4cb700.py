"""Case 0x4CB700 -- CGameText::DoAIUpdate(BOOLEAN active, LONG counter).

Exe disasm 0x4CB700-0x4CB715:
  mov edx,[esp+8]          ; counter
  xor eax,eax
  mov al,[ecx+0x6A]        ; m_AISpeed (BYTE, zero-extended)
  mov ecx,[ecx+0x5C]       ; m_id
  and ecx,eax              ; m_id & m_AISpeed
  and eax,edx              ; counter & m_AISpeed
  cmp eax,ecx
  sete al
  ret 8
Ours src/CGameText.cpp:357 returns (counter & m_AISpeed) ==
(m_AISpeed & m_id); active is ignored on both sides. Sets vary the
mask/id/counter bits and active garbage; returns 'u8' pins AL.
"""
import struct

CASE = {
    'name': 'CGameText::DoAIUpdate',
    'short': 'CGameText::DoAIUpdate',
    'exe': 0x4CB700,
    'ours': '?DoAIUpdate@CGameText@@UAEEEH@Z',
    'convention': 'thiscall',
    'this_class': 'CGameText',
    'this_size': 0x658,
    'members': ('m_AISpeed', 'm_id'),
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
    act = blk_alloc(4)
    cnt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('active', act, 4, 'val'),
                 ('counter', cnt, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_AISpeed'], struct.pack('<B', inp['speed'] & 0xFF))
    m.set_this(off['m_id'], struct.pack('<I', inp['id'] & 0xFFFFFFFF))
    m.set_arg('active', 0, struct.pack('<I', inp['active'] & 0xFFFFFFFF))
    m.set_arg('counter', 0, struct.pack('<I', inp['counter'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'mask0-match': dict(speed=0x00, id=0x1234, counter=0x0000, active=0),
    'mask0-junk': dict(speed=0x00, id=0x1234, counter=0xFFFF, active=1),
    'match-low8': dict(speed=0xFF, id=0x1234, counter=0x34, active=0),
    'mismatch-low8': dict(speed=0xFF, id=0x1234, counter=0x35, active=1),
    'id-high-ignored': dict(speed=0xFF, id=0xFFFFFF34, counter=0x34, active=2),
    'mask0f-match': dict(speed=0x0F, id=0xABCDEF05, counter=0xFFFFFFF5,
                         active=0xFFFFFFFF),
    'mask0f-mismatch': dict(speed=0x0F, id=0x00000005, counter=0xF4,
                            active=2),
    'mask80-match': dict(speed=0x80, id=0x80, counter=0x80, active=0),
    'mask80-mismatch': dict(speed=0x80, id=0x80, counter=0xFFFFFF7F,
                            active=1),
}
