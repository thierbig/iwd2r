"""CMessage51::MarshalMessage (exe 0x509100) - void thiscall(BYTE** data, DWORD*
size), a virtual: writes a walking order, either a point or a whole path request.

  0x509146  the target is asked for (GetShare) until neither shared nor denied;
            without it the size is 0 and nothing is written (0x509673)
  0x5091F5  with a request: the name of the target's area, its length as a byte
  0x509260  the two network ids, +0x18, "has a request"; without one the point
  0x5092F3  the request: side, the three counts, its fields, the area name, the
            terrain table, the ids of the source, every party member and every target
            (an object that is gone is 0, -1), the points and five longs.  The source
            pair shares the request's id and releases the message's (0x509405)

Kept difference: with a request the exe stores a size one byte short of what it writes
(0x54 instead of 0x55 at 0x509228), so its closing assert 0x5096E1 (line 0x4F8A) always
fires.  Ours stores the number of bytes written.  Nothing in the game sends this class,
so that arm is dead.  Here that one assert is answered and the exe's size is taken plus
one; every byte of the buffer, every call and every other assert are compared.  An assert
that ours raises is recorded, so a wrong count of ours still shows.
"""
import struct

import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS

msg_model.FUNCS['resreftext'] = (0x78A9F0, '?CopyToString@CResRef@@QBEXAAVCString@@@Z',
                                 msg_model.T, 1)
CASE = msg_model.message(
    0x1C, 'CMessage51::MarshalMessage', 'CMessage51::Marshal', 0x509100,
    ('map', '?MarshalMessage@CMessage51@@UAEXPAPAEPAI@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'),
     **msg_model.extra('getshare', 'releaseshare', 'assert', 'resreftext')})

FULL = dict(party=[0x51, 0x52], targets=[0x53], points=[(1, 2), (-3, 4), (5, -6)])
SETS = {
    'point': dict(),
    'point-waits': dict(rcs=[SHARED, DENIED, SUCCESS]),
    'gone': dict(rcs=[DENIED, BAD]),
    'gone-with-request': dict(request=FULL, rcs=[BAD]),
    'request': dict(request=FULL),
    'request-empty': dict(request=dict(party=[], targets=[], points=[])),
    'request-no-area-name': dict(request=FULL, area=b''),
    'request-short-area-name': dict(request=FULL, area=b'AR1'),
    'request-target-gone': dict(request=dict(FULL, party=[0x51, 0x99], targets=[0x98])),
    'request-source-gone': dict(request=dict(FULL, source=0x97)),
    'request-source-waits': dict(request=FULL, source_rcs=[DENIED, SHARED, SUCCESS]),
    'request-many': dict(request=dict(party=[0x51] * 6, targets=[0x53] * 9, points=[(7, 8)] * 20)),
    'no-buffer': dict(null='pData'),
    'no-size': dict(null='dwSize'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [(n, blk_alloc(4), 4, 'val') for n in ('pData', 'dwSize')])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    wire, cells = w.block('wire', 0x800, fill=77), w.block('results', 8, fill=5)
    w.p32(cells, wire)
    for i, n in enumerate(('pData', 'dwSize')):
        m.set_arg(n, 0, struct.pack('<I', 0 if inp.get('null') == n else cells + 4 * i))
    w.p32(this + 4, 0x1234)
    w.p32(this + 8, 0x5678)
    m.uc.mem_write(this + 0xC, struct.pack('<2i', 0x11223344, -7))
    w.p8(this + 0x18, 0x81)

    objects = {}
    area = w.block('area', 0x200)
    for i, key in enumerate((0x1234, 0x50, 0x51, 0x52, 0x53)):
        obj = w.block(f'object {key:#x}', 0x80, fill=100 + i)
        w.p32(obj + 0x12, area)
        rcs = {0x1234: 'rcs', 0x50: 'source_rcs'}.get(key)
        objects[key] = (inp.get(rcs, [SUCCESS]), obj)
    w.array(objects, share=True)

    request = inp.get('request')
    if request:
        req = w.block('request', 0x58, fill=9)
        lists = [w.block('party', 0x40), w.block('targets', 0x40), w.block('points', 0x100)]
        for i, key in enumerate(('party', 'targets', 'points')):
            w.p8(req + 7 + i, len(request[key]))
            w.p32(req + 0x38 + 4 * i, lists[i])
            flat = request[key] if key != 'points' else [v for p in request[key] for v in p]
            m.uc.mem_write(lists[i], struct.pack(f'<{len(flat)}i', *flat))
        w.p32(req + 0x2C, request.get('source', 0x50))
        w.p32(this + 0x14, req)

        def check(_m, a):
            if side == 'orig' and a[0] == 0x4F8A:
                return 0, None               # the size that is one short, see above
            return 0, ['assert']

        m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'action': check})
    w.stub('resreftext', lambda a: lib.put(a[1], inp.get('area', b'AR1000')) or 0, False)
    w.skip['results'] = range(4, 8)
    short = int(bool(request) and side == 'orig')

    def size():
        n = lib.u32(cells + 4)
        return ['size', [n + short if n else n]]

    m.at_end.append(size)
    w.snapshot()
    return m
