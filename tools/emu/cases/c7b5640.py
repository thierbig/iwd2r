"""0x7B5640 CKeyInfo::SetRepeat -- two byte fields + repeatCount reset.

exe 0x7B5640: al = arg0; `test al,al / jne` -> [this+5] = byte
[g_pChitin+0x1942] (m_nKeyboardDelay low byte, 0x7B5648-0x7B5653)
else [this+5] = al; al = arg1 -> [this+6] = byte [g_pChitin+0x1946]
(m_nKeyboardSpeed low byte) else arg1; [this] = 0 dword
(m_repeatCount) in BOTH rate arms (0x7B566E / 0x7B567D, order vs the
rate store differs between the arms); ret 8.  The delay arm leaves
m_repeatCount for the rate arms -- a zero rate still resets the
count (0x7B5663 falls through to the same stores).

ours: the same ternary chain + m_repeatCount = 0 (src/CKeyInfo.cpp).

Fixture: g_pChitin seeded per side, delay/speed bytes 0x5A/0xA5 at
each side's live offset (exe 0x1942/0x1946 per src/CChitin.h; ours
from the PDB) -- the same seam as the sibling ctor case c7b5600.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CKeyInfo::SetRepeat',
    'short': 'CKeyInfo::SetRepeat',
    'exe': 0x7B5640,
    'ours': 'CKeyInfo::SetRepeat',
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
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('repeatDelay', a1, 4, 'val'), ('repeatRate', a2, 4, 'val')])
    m.set_arg('repeatDelay', 0, struct.pack('<I', inp['delay'] & 0xFFFFFFFF))
    m.set_arg('repeatRate', 0, struct.pack('<I', inp['rate'] & 0xFFFFFFFF))

    # pre-state: stale count + stale fields -- both stores (rate bytes and
    # the count reset) must land for state to match.
    m.set_this(0, struct.pack('<IBBBB', 0x11223344, 0x77, 0x88, 0x99, 0xEE))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_delay, bytes([0x5A]))
    m.uc.mem_write(chitin + off_speed, bytes([0xA5]))
    return m


SETS = {
    # neither arg zero: no fallback
    'set1-typical': dict(delay=0x0F, rate=0x05),
    # delay 0 -> 0x5A fallback
    'set2-delay0': dict(delay=0, rate=0x05),
    # rate 0 -> 0xA5 fallback (exe: count reset BEFORE the rate store)
    'set3-rate0': dict(delay=0x0F, rate=0),
    # both zero
    'set4-all0': dict(delay=0, rate=0),
    # byte truncation: args with high bits (exe reads [esp+n] as byte)
    'set5-trunc': dict(delay=0x242, rate=0x343),
}
