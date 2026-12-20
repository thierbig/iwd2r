"""0x7B5600 CKeyInfo::CKeyInfo -- ctor: three bytes + repeatCount = 0.

exe 0x7B5600: eax = this; [this+4] = arg0 (keyCode); cl = arg1,
`test cl,cl / jne` -> fallback cl = byte [g_pChitin+0x1942]
(0x8CF6D8, m_nKeyboardDelay LOW BYTE, 0x7B5611-0x7B5617);
[this+5] = cl; cl = arg2 -> fallback byte [g_pChitin+0x1946]
(m_nKeyboardSpeed low byte, 0x7B5628-0x7B562E); [this+6] = cl;
[this+0] = 0 dword (m_repeatCount, 0x7B5637); ret 0xC.  Byte +7 is
NEVER written -- the fixture fills the whole 8-byte object with 0xAA
(c40fa30 ctor pattern) so both sides must prove the same covered set.

ours: the same ternary chain (src/CKeyInfo.cpp), with the int->byte
truncation of m_nKeyboardDelay/m_nKeyboardSpeed matching the exe's
byte read of the same fields.

Fixture: g_pChitin global seeded per side (exe 0x8CF6D8 pinned;
ours ('map', '?g_pChitin@@3PAVCChitin@@A')), one chitin blob whose
delay/speed cells are seeded at each side's live offset (exe pins
0x1942/0x1946 per src/CChitin.h; ours resolved from the PDB), byte
values 0x5A / 0xA5 -- nonzero, so a fallback arm's fetch shows up as
0x5A/0xA5 in state while a passed-in arg shows its own value.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CKeyInfo::CKeyInfo',
    'short': 'CKeyInfo ctor',
    'exe': 0x7B5600,
    'ours': 'CKeyInfo::CKeyInfo',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

EXE_DELAY_OFF = 0x1942     # CChitin::m_nKeyboardDelay (src/CChitin.h pin)
EXE_SPEED_OFF = 0x1946     # CChitin::m_nKeyboardSpeed


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'orig':
        off_delay, off_speed = EXE_DELAY_OFF, EXE_SPEED_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CChitin')
        off_delay = offs['m_nKeyboardDelay'][0]
        off_speed = offs['m_nKeyboardSpeed'][0]

    this = blk_alloc(0x10)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('keyCode', a1, 4, 'val'), ('repeatDelay', a2, 4, 'val'),
                 ('repeatRate', a3, 4, 'val')])
    m.set_arg('keyCode', 0, struct.pack('<I', inp['key'] & 0xFFFFFFFF))
    m.set_arg('repeatDelay', 0, struct.pack('<I', inp['delay'] & 0xFFFFFFFF))
    m.set_arg('repeatRate', 0, struct.pack('<I', inp['rate'] & 0xFFFFFFFF))

    # prove the ctor covers every byte it should: 0xAA fill, ctor must
    # overwrite all but the exe-untouched pad byte +7.
    m.set_this(0, b'\xAA' * CASE['this_size'])

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_delay, bytes([0x5A]))
    m.uc.mem_write(chitin + off_speed, bytes([0xA5]))
    return m


SETS = {
    # no fallback: all three args nonzero
    'set1-typical': dict(key=0x41, delay=0x0F, rate=0x05),
    # delay 0 -> m_nKeyboardDelay low byte (0x5A)
    'set2-delay0': dict(key=0x41, delay=0, rate=0x05),
    # rate 0 -> m_nKeyboardSpeed low byte (0xA5)
    'set3-rate0': dict(key=0x41, delay=0x0F, rate=0),
    # all zero: both fallbacks + key 0
    'set4-all0': dict(key=0, delay=0, rate=0),
    # high bytes set: proves the BYTE read (only 0xFF survives, not 0x FFxx)
    'set5-bytes': dict(key=0xFF, delay=0xFF, rate=0xFF),
    # arg bytes whose high bits are set -- exe reads [esp+n] as byte
    'set6-trunc': dict(key=0x141, delay=0x242, rate=0x343),
}
