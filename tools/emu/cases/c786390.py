"""CASE 0x786390 CDimm::GetMemoryAmount (ours
?GetMemoryAmount@CDimm@@QAEHXZ, src/CDimm.cpp:1363; memory-tier selector:
reads this->dwTotalPhysicalMemory at +0xDE and g_pChitin->dwPlatformId at
+0xFA, returns 2/1/0 by platform-dependent thresholds -- NT (2): <23MB -> 2,
<31MB -> 1, else 0; non-NT: <15MB -> 2, <23MB -> 1, else 0).

exe body 0x786390-0x7863db vs ours 0x4b7740-0x4b7785 -- identical
semantics, same offsets BOTH sides:
  mov ecx,[ecx+0xde]              this->dwTotalPhysicalMemory (+0xDE; exe
                                  and ours identical, confirming the
                                  #guess-marked src/CDimm.h:105 offset)
  g_pChitin->dwPlatformId         exe: mov edx,[0x8cf6d8]; mov esi,[edx+
                                  0xfa]; cmp esi,2 / ours: mov eax,
                                  [0xecc280]; cmp dword [eax+0xfa],2
                                  (chitin +0xFA both sides)
  NT arm:  cmp 0x1700000 jb->2 / cmp 0x1f00000 jae->0 / ->1
  else arm: cmp 0xf00000 jb->2 / cmp 0x1700000 jae->0 / ->1
  (ours' else tail folds the last split into cmp/sbb/neg 0x4b7781-5 vs
  the exe's explicit cmp/jae/mov pairs -- compiler traffic, invisible)

Fully self-contained: NO stubs, no calls.  Fixture reuses the row-7
chitin pattern (c4821C0): g_pChitin planted per side (exe [0x8cf6d8] /
ours ('map',?g_pChitin@@3PAVCChitin@@A)) to a fake chitin blk, this =
a CDimm blk with +0xDE planted; both dwords drive the branch and the
return value compares absolutely.

Sets: gma-nt-lo / gma-nt-mid / gma-nt-hi (platform=2, 22/24/31MB -> 2/1/
0, 31MB exactly on the jae boundary) and gma-9x-lo / gma-9x-mid /
gma-9x-hi (platform=1, 14/16/23MB -> 2/1/0, 23MB exactly on the
non-NT boundary).
"""
import struct

CASE = {
    'name': 'CDimm::GetMemoryAmount',
    'short': 'DimmMem',
    'exe': 0x786390,
    'ours': ('map', '?GetMemoryAmount@CDimm@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'image': [],
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

MB = 1024 * 1024

W = dict(platform=2, mem=22 * MB)
SETS = {
    'gma-nt-lo': dict(W),
    'gma-nt-mid': dict(W, mem=24 * MB),
    'gma-nt-hi': dict(W, mem=31 * MB),
    'gma-9x-lo': dict(W, platform=1, mem=14 * MB),
    'gma-9x-mid': dict(W, platform=1, mem=16 * MB),
    'gma-9x-hi': dict(W, platform=1, mem=23 * MB),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    this = blk_alloc(0x100)
    chitin = blk_alloc(0x800)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, 0x100, [])
    m.uc.mem_write(a('chitin'), pack('<I', chitin))
    m.uc.mem_write(chitin + 0xFA, pack('<I', inp['platform']))
    m.uc.mem_write(this + 0xDE, pack('<I', inp['mem']))

    return m
