"""CDimm::LocalReadResource (exe 0x787180) - int thiscall(CRes* pRes, DWORD
nNumberOfBytesToRead, DWORD nOffset), ret 0xC: reads part of a resource that is
a loose file in one of the extra folders into its buffer.

  0x7871D9, 0x7871DE  no resource, or one without a buffer -> 0
  0x787209  an empty name -> 0
  0x7872AA  the folder is number ~id >> 20 of the list (unsigned shift)
  0x787346  a fixed-size type (size >= 0) sits at data offset + size times the
            low 14 bits of the id; otherwise the data offset alone
  0x78736E  folder + name + "." + type, flags 0x8000; not there -> 0
  0x787381  seek to offset + nOffset, 0x787395 read into buffer + nOffset

Runs on the model file system of tools/emu/lib_model.py: path, seek, read size,
where the bytes land and how many came are all compared.
"""
import struct

import lib_model

CASE = {
    'name': 'CDimm::LocalReadResource',
    'short': 'CDimm::LocalReadResource',
    'exe': 0x787180,
    'ours': ('map', '?LocalReadResource@CDimm@@QAEHPAVCRes@@II@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {**lib_model.RES_EXTRA,
              **lib_model.extra('cstring', 'cfile', 'mem_ours')},
    'returns': 'u32',
}

FILES = {'override\\AR1000.ARE': bytes(range(1, 65))}
SETS = {
    'null': dict(null=True),
    'no-buffer': dict(nobuf=True, files=FILES),
    'no-name': dict(resref=b'\0' * 8, files={'override\\.ARE': b'1234'}),
    'whole': dict(files=FILES, n=64),
    'second-half': dict(files=FILES, n=32, at=32),
    'past-end': dict(files=FILES, n=64, at=40),
    'none': dict(files=FILES, n=0),
    'missing': dict(files={}),
    'data-offset': dict(files=FILES, dataoff=8, n=8, at=4),
    'fixed-size': dict(files=FILES, dataoff=4, size=10, n=10),              # id low bits 3
    'fixed-size-offset': dict(files=FILES, dataoff=4, size=10, n=4, at=5),
    'fixed-size-zero': dict(files=FILES, dataoff=4, size=0, n=4),
    'fixed-size-high-bits': dict(files=FILES, res_id=0xFFF1C002, size=9, n=4),
    'fixed-size-negative': dict(files=FILES, dataoff=4, size=-2, n=4),
    'folder-1': dict(res_id=0xFFE00001, files=FILES, n=4),
    'folder-of-archive-id': dict(res_id=5, files=FILES, n=4),
    'folder-not-found': dict(folder=None, files={'AR1000.ARE': b'abc'}, n=3),
    'name-8': dict(resref=b'ABCDEFGH', rtype=0xFFFF, ext=b'2DA', n=8,
                   files={'override\\ABCDEFGH.2DA': b'12345678'}),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    this = blk_alloc(CASE['this_size'])
    arg, count, offset = blk_alloc(4), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pRes', arg, 4, 'val'), ('nNumberOfBytesToRead', count, 4, 'val'),
                 ('nOffset', offset, 4, 'val')])
    inp = dict(inp)
    null, files = inp.pop('null', False), inp.pop('files', None)
    m.uc.mem_write(count, struct.pack('<I', inp.pop('n', 0)))
    m.uc.mem_write(offset, struct.pack('<I', inp.pop('at', 0)))
    data = 0 if inp.pop('nobuf', False) else m._bump(0x80)
    lib = lib_model.Lib(m, side, addrs, files=files)
    res = lib_model.plant_res(lib, pe, addrs, this, data=data, **inp)
    m.uc.mem_write(arg, struct.pack('<I', 0 if null else res))
    return m
