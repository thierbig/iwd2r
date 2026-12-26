"""0x504690 CButtonData::operator= (evidence docs/evidence/504690.md).

Both sides: thiscall member-wise copy, returns this (eax = ecx on
entry, ret 4).  Exe 0x504690..0x504735 (pack(2) layout, src/
CButtonData.h): three CResRef copies through CResRef::operator=
0x78AC30 (the name both per src/CResRef.cpp:149 and the exe callee --
dead-sret-temp two-push caller pattern at 0x504699/0x5046AC/
0x5046E2) for m_icon +0x0, m_launcherIcon +0xC, m_abilityId.m_res
+0x20; direct copies for m_name +8, m_launcherName +0x14, m_count
+0x18, CAbilityId scalars +0x1A/+0x1C/+0x1E/+0x28/+0x2A/+0x2E/+0x32/
+0x36/+0x37/+0x38, m_bDisabled +0x3A, m_bDisplayCount +0x3B.

Fixture notes:
- NO stubs: both sides run their own real code all the way down.  The
  exe inlines CAbilityId::operator= into 0x504690 (its three 0x78AC30
  calls are real exe CResRef::operator= bodies, 8-byte memcpys); ours
  calls its out-of-line CAbilityId::operator= (src/CButtonData.cpp,
  exe counterpart 0x4B9270) which calls ours' CResRef::operator=
  (same function the 0x78AC30 comment names).  Each side's callee
  choice is its own real compiled code, so nothing is masked -- the
  full 'this' region compare is the evidence.
- Known benign shape difference (Task-184 doctrine): store ORDER
  differs -- the exe hoists m_count +0x18 before the CAbilityId
  fields; ours assigns it after (source order).  Final state must be
  identical; the verdict may be EQUAL(state).
- arg 'src' is pushed by reference; both sides see the same source
  bytes (identical block addresses via BLK_PTR reset).

Sets: pre-dirty destination + populated source (every field must
change), zeroed source over a dirty destination (resrefs and scalars
must clear), and a second populated source (per-set value split).
Expected EQUAL / EQUAL(state) on every set.
"""

import struct

CASE = {
    'name': 'CButtonData::operator=',
    'short': '3x CResRef::operator= + scalar field copies, returns this',
    'exe': 0x504690,
    'ours': ('map', '??4CButtonData@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'returns': 'ptr',
    'this_class': 'CButtonData',
    'this_size': 0x3C,
    'members': (),
    'field_mapped': False,
    'extra': {},
}


def _src(icon, licon, res, name, lname, count, disabled, dispcount):
    b = bytearray()
    b += icon.ljust(8, b'\0')[:8]                       # +00 m_icon
    b += struct.pack('<i', name)                        # +08 m_name
    b += licon.ljust(8, b'\0')[:8]                      # +0C m_launcherIcon
    b += struct.pack('<i', lname)                       # +14 m_launcherName
    b += struct.pack('<hhhh', count, -1, 2, 3)          # +18 count, +1A/1C/1E
    b += res.ljust(8, b'\0')[:8]                        # +20 m_abilityId.m_res
    b += struct.pack('<hiii', 7, 0x11111111, -2, 0x33333333)
    # +28 targetType, +2A field_10, +2E field_14, +32 field_18
    b += struct.pack('<BBhBB', 9, 0x7F, -2, disabled, dispcount)
    # +36 m_nClass, +37 field_1D, +38 field_1E, +3A m_bDisabled, +3B display
    assert len(b) == 0x3C
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    this = blk_alloc(0x3C)
    src = blk_alloc(0x3C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('src', src, 0x3C, 'ref')])
    m.uc.mem_write(this, bytes([inp['dirty']]) * 0x3C)
    m.uc.mem_write(src, inp['src'])
    return m


SETS = {
    # dirty destination + populated source: every field must be written
    'assign-populated': dict(
        dirty=0x11,
        src=_src(b'BOWAZ01\0', b'WOODSUP\0', b'BoltARW\0',
                 0x1234, 0x55AA55AA, 3, 1, 0)),
    # zeroed source over a dirty destination: resrefs and scalars clear
    'assign-zero-src': dict(
        dirty=0x22,
        src=_src(b'', b'', b'', 0, 0, 0, 0, 0)),
    # second populated source: per-set value split
    'assign-populated-2': dict(
        dirty=0x44,
        src=_src(b'SCRL01\0\0', b'BOW03\0\0', b'AROW01\0\0',
                 -7, 0x0F0F0F0F, 12, 0, 1)),
}
