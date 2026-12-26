"""0x7B2F60 CVidBitmap::GetPixelColor(RGBQUAD& color, INT nX, INT nY, BOOL bLoaded)

Exe flow (0x7B2F60, ret 0x10; NULL-this UtilAssert arm not exercised):
  0x7B2F60  mov ecx,[esi+0xA4]; test -> UtilAssert arm (not exercised)
  bLoaded != 0 ([ebp+0x14]):
            push [esi+0xB6] m_bDoubleSize; push color; push nY; push nX;
            ecx=[esi+0xA4]; call 0x77EFD0 CResBitmap::GetPixelColor;
            eax=1; ret 0x10
  bLoaded == 0:
            call 0x77EC60 CResBitmap::Demand; test eax; je -> xor eax,eax;
            ret 0x10 (Demand-NULL arm)
            else same GetPixelColor call, call 0x77F190 Release, eax=1, ret 0x10
Ours 0x819FA0 call-for-call same; Demand-NULL arm falls through eax=0, ret 0x10.

Fixture: color out-param ('color', blk, 4, 'ref') seeded 0xFFFFFFFF, written by
the CResBitmap::GetPixelColor stub through stack slot 2 (bytes 0x11 0x22 0x33 0);
nX/nY/bLoaded val args; pRes planted per side exe 0xA4 frozen / ours live PDB.
Stub waivers: Demand/Release/GetPixelColor refcount+decode plumbing stubbed
separately; member m_bDoubleSize at live offset per side.
"""
import struct

CASE = {
    'name': 'CVidBitmap::GetPixelColor',
    'short': 'CVidBitmap::GetPixelColor',
    'exe': 0x7B2F60,
    'ours': ('map', '?GetPixelColor@CVidBitmap@@QAEHAAURGBQUAD@@HHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidBitmap',
    'this_size': 0xBA,
    'members': (),
    'field_mapped': False,
    'extra': {
        'demand_orig': 0x77EC60,        # frozen: CResBitmap::Demand
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),  # hides CRes::Demand
        'gpc_orig': 0x77EFD0,           # frozen: CResBitmap::GetPixelColor
        'gpc_ours': ('map', '?GetPixelColor@CResBitmap@@QAEHHHAAURGBQUAD@@H@Z'),
        'rel_orig': 0x77F190,           # frozen: CRes::Release
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    fakeres = blk_alloc(0x20)              # non-NULL pRes pointee (unread)
    colorblk = blk_alloc(4)                # RGBQUAD out-param, stub-written
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('color', colorblk, 4, 'ref'),
                 ('nx', blk_alloc(4), 4, 'val'),
                 ('ny', blk_alloc(4), 4, 'val'),
                 ('loaded', blk_alloc(4), 4, 'val')])
    m.set_arg('color', 0, struct.pack('<I', 0xFFFFFFFF))
    m.set_arg('nx', 0, struct.pack('<i', inp['nx']))
    m.set_arg('ny', 0, struct.pack('<i', inp['ny']))
    m.set_arg('loaded', 0, struct.pack('<I', inp['loaded']))
    if side == 'ours':
        import layout
        pres = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                  'CVidBitmap')['pRes'][0]
    else:
        pres = 0xA4
    m.set_this(pres, struct.pack('<I', fakeres))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    demand_ret = {'rets': [0]} if inp.get('demand_null') else \
        {'ret': fakeres}
    stub('CResBitmap::Demand', addrs['demand_' + side], 'thiscall', 0, 0,
         default=demand_ret)
    stub('CResBitmap::GetPixelColor', addrs['gpc_' + side], 'thiscall', 4, 16,
         writes=[(2, [(0x11, 1), (0x22, 1), (0x33, 1), (0, 1)])])
    stub('CRes::Release', addrs['rel_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    return m


SETS = {
    'loaded1-direct': dict(nx=0x2A, ny=0x3B, loaded=1),
    'loaded0-demand-release': dict(nx=0x2A, ny=0x3B, loaded=0),
    'loaded0-demand-null': dict(nx=0x2A, ny=0x3B, loaded=0, demand_null=True),
}
