"""0x402B10 C2DArray::Demand -- demand the loaded resource.

Exe (23 instrs): [this+8] CResRef vs "" via CResRef::operator==(LPCSTR)
0x78ABB0 (`test eax,eax; je` -> ZERO keeps going, nonzero = equal bails
FALSE); then the CResHelper pRes guard: [this+4] NULL -> FALSE; else
CRes::Demand (DIRECT call 0x7808E0 at 0x402B33, ecx = pRes -- ours now
uses the same qualified `pRes->CRes::Demand()`; an unqualified
`pRes->Demand()` binds the CResText::Demand shadow, ours 0x6F41B0) and
`setne al` on a RE-LOAD of [this+4] -- the return lane rides the
member, not Demand's return value.

Both callees own real resource-manager bodies (file loads) and are
stubbed as a paired name on both sides; each set scripts the compare
ret so exactly one branch arm runs and the call records prove the
other arm's callee stayed cold.  C2DArray::Demand itself was driven as
a stub from c428ad0; this case drives its body.

this plant (exe layout per src/CRes.h + src/C2DArray.h comments):
bLoading@0, pRes@4, cResRef@8 (8-byte RESREF, planted NUL-padded).

Sets cover: ok demand (ret 1, both callees fire), empty resref (ret 0,
Demand cold), NULL pRes (ret 0, Demand cold), pRes == -1 boundary
(ret 1; the setne re-load sees the non-zero member).
"""

import struct

CASE = {
    'name': 'C2DArray::Demand',
    'short': 'C2DArray::Demand',
    'exe': 0x402B10,
    'ours': ('map', '?Demand@C2DArray@@QAEHXZ'),
    'convention': 'thiscall',
    'returns': 'u8',
    'this_class': 'C2DArray',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cmp': 0x78ABB0,
        'cmp_ours': ('map', '??8CResRef@@QBEHPBD@Z'),
        'dem': 0x7808E0,
        'dem_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # bLoading@0, pRes@4, cResRef@8 (8 bytes, NUL-padded), rest zero
    m.uc.mem_write(this, struct.pack('<II', 0, inp['pres'])
                   + inp['resref'].ljust(8, b'\0')
                   + struct.pack('<I', 0))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # the "" literals are per-image; mask receiver and arg, script the ret
    m.add_stub({'name': 'CResRef::operator==(LPCSTR)', 'kind': 'code',
                'addr': a('cmp'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'rets': inp['cmp']})
    dem = {'name': 'CRes::Demand', 'kind': 'code', 'addr': a('dem'),
           'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
           'default': {'ret': 0}}
    m.add_stub(dem)
    return m


_p = 0x600DC0DE  # planted pRes: non-null, non-image, identical both sides

SETS = {
    # operator== ret 0 = NOT empty -> guard chain runs, Demand fires, ret 1
    'ok': dict(resref=b'DEMO', pres=_p, cmp=[0], demand=True),
    # cResRef == "" (== ret 1) -> FALSE before the pRes guard, Demand cold
    'empty-resref': dict(resref=b'', pres=_p, cmp=[1], demand=False),
    # pRes NULL -> FALSE after the resref check passes, Demand cold
    'null-pres': dict(resref=b'DEMO', pres=0, cmp=[0], demand=False),
    # pRes = -1 boundary: setne on the member, not Demand's ret
    'pres-minus-one': dict(resref=b'DEMO', pres=0xFFFFFFFF, cmp=[0],
                           demand=True),
}
