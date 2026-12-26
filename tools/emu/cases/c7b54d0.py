"""Differential case for CWarp::SetVideoMode (exe 0x7B54D0;
evidence docs/evidence/7B54D0.md).

  7b54d0  mov eax,DWORD PTR [esp+0x4]
  7b54d4  push esi
  7b54d5  mov esi,ecx
  7b54d7  push edi
  7b54d8  mov ecx,DWORD PTR ds:0x8cf6d8
  7b54de  push eax
  7b54df  mov edi,DWORD PTR [esi+0x4]
  7b54e2  add ecx,0x7ea
  7b54e8  call 0x7951b0
  7b54ed  test eax,eax
  7b54ef  mov DWORD PTR [esi+0x4],eax
  7b54f2  je 0x7b551e
  7b54f4  mov edx,DWORD PTR ds:0x906908
  7b54fa  cmp esi,DWORD PTR [edx+0x3c4]
  7b5500  jne 0x7b551e
  7b5502  mov edx,DWORD PTR [eax]
  7b5504  push 0x1
  7b5506  push 0x0
  7b5508  push edi
  7b5509  mov ecx,eax
  7b550b  call DWORD PTR [edx+0x5c]
  7b550e  mov eax,ds:0x8cf6d8
  7b5513  lea ecx,[eax+0x7f2]
  7b5519  call 0x7b6960
  7b551e  mov ecx,DWORD PTR [esi+0x4]
  7b5521  xor eax,eax
  7b5523  test ecx,ecx
  7b5525  pop edi
  7b5526  pop esi
  7b5527  setne al
  7b552a  ret 0x4

Takes the mode from the video object of g_pChitin, stores it, and only when it
is not NULL and this is the active engine of CWarp::pChitin (exe 0x906908)
activates it (vtable +0x5C: previous mode, NULL window, TRUE) and initialises
the blitter of g_pChitin.  The two globals point at different objects here, so
using the wrong one shows.  Returns whether there is a mode.
"""

CASE = {
    'name': 'CWarp::SetVideoMode',
    'short': 'CWarp::SetVideoMode',
    'exe': 0x7B54D0,
    'ours': ('map', '?SetVideoMode@CWarp@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CWarp',
    'this_size': 0x28,
    'members': ('pVidMode',),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'warp_orig': 0x906908,
        'warp_ours': ('map', '?pChitin@CWarp@@2PAVCChitin@@A'),
        'getmode_orig': 0x7951B0,
        'getmode_ours': ('map', '?GetVidMode@CVideo@@QAEPAVCVidMode@@H@Z'),
        'init_orig': 0x7B6960,
        'init_ours': ('map', '?Init@CVidBlitter@@QAEXXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    import layout
    from machine import blk_alloc
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('a1', inp['which'])])
    ours = lambda cls, name: layout.our_offsets(ctx['pdb'], cls)[name][0]
    video, blitter, active = ((0x7EA, 0x7F2, 0x3C4) if side == 'orig' else
                              (ours('CChitin', 'cVideo'),
                               ours('CChitin', 'cVideo') + ours('CVideo', 'cVidBlitter'),
                               ours('CChitin', 'pActiveEngine')))
    real, warp, mode = blk_alloc(0x900), blk_alloc(0x400), blk_alloc(0x10)
    table, slots = accessor.vtable(m, 0x40)
    accessor.poke(m, addrs['chitin_' + side], real.to_bytes(4, 'little'))
    accessor.poke(m, addrs['warp_' + side], warp.to_bytes(4, 'little'))
    accessor.poke(m, mode, table.to_bytes(4, 'little'))
    this = m.this_addr.to_bytes(4, 'little')
    accessor.poke(m, warp + active, this if inp['active'] else bytes(4))
    accessor.poke(m, real + active, bytes(4) if inp['active'] else this)
    accessor.plant(m, ctx['off'][side]['pVidMode'], accessor.SENTINEL if inp['prev'] else 0)
    named = lambda name, at: (lambda _m, a: (0, [a[0] - at]))
    accessor.stub(m, 'CVideo::GetVidMode', addrs['getmode_' + side], nargs=1,
                  action=lambda _m, a: (mode if inp['mode'] else 0, [a[0] - real - video, a[1]]))
    accessor.stub(m, 'CVidBlitter::Init', addrs['init_' + side],
                  action=named('blitter', real + blitter))
    for i, code in enumerate(slots):
        accessor.stub(m, f'CVidMode vtable +0x{4 * i:X}', code, nargs=3, masks=[None, None, None, 0xFF])
    return m


SETS = {
    'active': {'which': 1, 'mode': True, 'active': True, 'prev': True},
    'active-first-mode': {'which': 0, 'mode': True, 'active': True, 'prev': False},
    'not-active': {'which': 1, 'mode': True, 'active': False, 'prev': True},
    'no-mode': {'which': 9, 'mode': False, 'active': True, 'prev': True},
    'no-mode-not-active': {'which': -1, 'mode': False, 'active': False, 'prev': False},
}
