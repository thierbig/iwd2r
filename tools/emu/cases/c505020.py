"""0x505020 CMessageScreenShake::MarshalMessage -- differential emu case.

exe (Ghidra): NULL guard -> UtilAssert cold; *dwSize = 5; write
*pData[0..2) = WORD this+0xC (m_duration), [2] = CHAR this+0xE
(m_magnitudeX), [3] = CHAR this+0xF (m_magnitudeY), [4] = BOOLEAN
this+0x10 (m_bOverride, raw byte store), cnt==dwSize assert cold.
NO GetShare/ReleaseShare -- this message has no target object read
(the only UtilAssert refs are the cold line asserts; no globals).
Ours (src/CMessage.cpp:16658) is the same shape.  ok-neg proves the
CHAR store width: if the magnitudeX store were 4 bytes, [4] would
read FF instead of the planted m_bOverride.

Fixture (reduced clone of the 0x503210 CMessagePlaySound marshal
case -- no sprite, no baldur chain, no share stubs; see that file
for the slots/preseed rationale):
- stack args are BYTE** pData / DWORD* dwSize: slots block planted
  [bufslot]=buf, [sizeslot]=0xBEEF seed so the *dwSize write (5) is
  an observable final-state write.
- buf pre-seeded 0x5A; every set overwrites [0..5) from the planted
  message fields (final-state compared); bytes [5..32) must stay 0x5A
  (no over-marshal).
- the exe STATICBUFFERSIZE global is planted 0x4000 so its (cold)
  compare matches ours' folded constant.
"""
import struct
from pathlib import Path

EXE_RUN = 0x505020
EXE_SBSZ = 0x8ABE0C           # exe STATICBUFFERSIZE file-static

CASE = {
    'name': 'CMessageScreenShake::MarshalMessage',
    'short': 'msg screenshake marshal',
    'exe': EXE_RUN,
    'ours': ('map', '?MarshalMessage@CMessageScreenShake@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageScreenShake',
    'this_size': 0x14,        # 0xC CMessage head + WORD + 2 CHAR + BOOLEAN
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'sbsz_orig': EXE_SBSZ,
    },
}

_BASE = dict(dur=0x2D0, mx=-8, my=8, ov=1, seed=0xBEEF)

SETS = {
    # dwSize=5, buf[0..5) = duration/magX/magY/override
    'ok':         dict(_BASE),
    # extremes: WORD 0xFFFF, CHAR -128 / 127, BOOLEAN 0x55 raw
    'ok-extreme': dict(_BASE, dur=0xFFFF, mx=-128, my=127, ov=0x55),
    # magX CHAR width: -1 must store one FF byte at [2] only
    'ok-neg':     dict(_BASE, mx=-1, my=1, ov=2),
    # all-zero payload still marshals the full 5 bytes
    'ok-zero':    dict(_BASE, dur=0, mx=0, my=0, ov=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    buf = blk_alloc(0x20)
    slots = blk_alloc(0x10)
    bufslot, sizeslot = slots, slots + 4

    # MarshalMessage(BYTE** pData, DWORD* dwSize): 'ref' pushes the
    # slot's address, so pData/sizeslot ARE the pushed arg values
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    # message fields: m_duration @+0xC, m_magnitudeX @+0xE,
    # m_magnitudeY @+0xF, m_bOverride @+0x10
    m.uc.mem_write(this + 0xC, struct.pack('<H', inp['dur']))
    m.uc.mem_write(this + 0xE, struct.pack('<b', inp['mx']))
    m.uc.mem_write(this + 0xF, struct.pack('<b', inp['my']))
    m.uc.mem_write(this + 0x10, struct.pack('<B', inp['ov']))

    # pData/dwSize slots + preseeded buffer (only [0..5) may change)
    m.uc.mem_write(bufslot, struct.pack('<I', buf))
    m.uc.mem_write(sizeslot, struct.pack('<I', inp['seed']))
    m.uc.mem_write(buf, b'\x5a' * 0x20)

    if o:
        m.uc.mem_write(addrs['sbsz_orig'], struct.pack('<I', 0x4000))

    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msg = layout.our_offsets(pdb, 'CMessageScreenShake')
        assert msg['m_duration'][0] == 0xC, 'm_duration moved'
        assert msg['m_magnitudeX'][0] == 0xE, 'm_magnitudeX moved'
        assert msg['m_magnitudeY'][0] == 0xF, 'm_magnitudeY moved'
        assert msg['m_bOverride'][0] == 0x10, 'm_bOverride moved'
    return m
