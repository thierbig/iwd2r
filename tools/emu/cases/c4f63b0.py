"""0x4F63B0 CMessageStartScroll::CMessageStartScroll(pArea, src, dest, speed,
caller, target).

Field-store ctor with one string branch (exe 0x4F63B0, SEH frame): derived
vptr 0x848B78, caller -> +8, target -> +4, then the inline CString default
ctor storing the shared empty-CString tombstone [0x8C1758] into m_sAreaString
(+0xC); if pArea == 0 the body calls CString::operator=(const char*) 0x7FCD57
with the "" literal, else CResRef::CopyToString 0x78A9F0 with ECX =
&pArea->m_resRef and arg0 = &m_sAreaString; finally src.x/y -> +0x10/+0x14,
dest.x/y -> +0x18/+0x1C, speed byte -> +0x20.  Ours (src/CMessage.cpp:21562)
is the same body; m_sAreaString@0xC / m_src@0x10 / m_dest@0x18 / m_speed@0x20
(src/CMessage.h:1649).

CString plumbing follows the c4268f0 doctrine (same tombstone global, same
CopyToString shape):
- the exe inline default-ctor store reads tombstone [0x8C1758]; planted 0 so
  both sides carry the empty string as a zero slot (the real value is an
  exe-image rep pointer -- representation only).  Ours calls real
  ??0CString@@QAE@XZ: ours-only inline_ok no-op stub (c43d590 ctordef rule).
- CopyToString is stubbed BOTH sides with rets_writes [(0, [nameblk])]: the
  write lands on whatever arg0 address each side's real code pushed (exe
  &this+0xC, ours its own m_sAreaString address -- live offsets stay out of
  the case), so the arg0 wiring is a compared write while the nameblk (same
  fixture address both sides) carries the set's resref.  The area blob's
  resref bytes at +0x1F0 are planted but never read by the stubbed body.
- the "" assignment stubs operator=(const char*) both sides (exe 0x7FCD57 /
  ours ??4CString@@QAEAAV0@PBD@Z) as inline_ok no-ops: both slots are already
  the shared empty (tombstone 0 / zero-seeded), and inline_ok covers ours
  inlining the assign.

Scalar args are 8 stack dwords on both sides (CPoint by value x2, BYTE speed
pushed as a dword, caller, target) in declaration order.  vptr_norm on,
returns 'ptr' (both hand back `this`).

Sets: named area, NULL area (the "" branch), extremes/negative points with
speed 0xFF, empty resref name.
"""

import struct

CASE = {
    'name': 'CMessageStartScroll::CMessageStartScroll',
    'short': 'CMsgStartScroll::ctor',
    'exe': 0x4F63B0,
    'ours': 'CMessageStartScroll::CMessageStartScroll',
    'convention': 'thiscall',
    'this_class': 'CMessageStartScroll',
    'this_size': 0x24,
    'members': ('m_sAreaString', 'm_src', 'm_dest', 'm_speed'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {
        'tomb': 0x8C1758,          # exe shared empty-CString tombstone global
        'cts': 0x78A9F0,           # exe CResRef::CopyToString(CString&)
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'eq': 0x7FCD57,            # exe CString::operator=(const char*)
        'eq_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    area = blk_alloc(0x210)        # reaches CGameArea::m_resRef at +0x1F0
    nameblk = blk_alloc(0x10)
    args = [('pArea', blk_alloc(4), 4, 'val')]
    args += [(n, blk_alloc(4), 4, 'val') for n in
             ('srcX', 'srcY', 'destX', 'destY', 'speed', 'caller', 'target')]
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, 0x24, args)

    m.set_arg('pArea', 0, struct.pack('<I', area if inp['area'] else 0))
    for n in ('srcX', 'srcY', 'destX', 'destY'):
        m.set_arg(n, 0, struct.pack('<i', inp[n]))
    m.set_arg('speed', 0, struct.pack('<I', inp['speed'] & 0xFF))
    for n in ('caller', 'target'):
        m.set_arg(n, 0, struct.pack('<i', inp[n]))

    name = inp['name'].encode('latin-1')[:8]
    m.uc.mem_write(nameblk, name + b'\0' * (0x10 - len(name)))
    # the CResRef the (stubbed) CopyToString receiver points at; never read
    m.uc.mem_write(area + 0x1F0, name + b'\0' * 2)
    if side == 'orig':
        # the inline default-ctor store's source: shared empty rep slot
        m.uc.mem_write(a('tomb'), struct.pack('<I', 0))

    if side == 'ours':
        # exe inlines the member default ctor (tombstone store); ours calls it
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': a('ctordef'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CResRef::CopyToString(CString&)', 'kind': 'code',
                'addr': a('cts'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0},
                'rets_writes': [[(0, [nameblk])]]})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': a('eq'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0},
                'inline_ok': True})
    return m


SETS = {
    # named area: CopyToString(&m_sAreaString) branch, ordinary points
    'set1-named': dict(area=1, name='AR1000', srcX=16, srcY=32,
                       destX=320, destY=240, speed=6, caller=1001, target=1002),
    # NULL area: operator=("") branch, zero points
    'set2-null-area': dict(area=0, name='', srcX=0, srcY=0, destX=0, destY=0,
                           speed=0, caller=0, target=0),
    # extremes: negative/INT extremes, speed 0xFF, 8-char resref
    'set3-extremes': dict(area=1, name='MWITEMS2', srcX=-1, srcY=-2,
                          destX=0x7FFFFFFF, destY=-0x80000000, speed=0xFF,
                          caller=-1, target=-0x80000000),
    # area present but empty resref name
    'set4-empty-name': dict(area=1, name='', srcX=5, srcY=6, destX=7, destY=8,
                            speed=1, caller=3, target=4),
}
