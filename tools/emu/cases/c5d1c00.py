"""Differential case for CInfinity::UpdateLightning (exe 0x5D1C00;
evidence docs/evidence/5D1C00.md).

  5d1c00  mov eax,ds:0x8cf6dc
  5d1c05  mov eax,DWORD PTR [eax+0x3c4]
  5d1c0b  test eax,eax
  5d1c0d  push esi
  5d1c0e  je 0x5d1c20
  5d1c10  mov esi,DWORD PTR [eax+0x4]
  5d1c13  call 0x5ce960
  5d1c18  mov DWORD PTR [esi+0xa4],eax
  5d1c1e  pop esi
  5d1c1f  ret

Stores GetGlobalLighting in rgbGlobalTint of the active engine's video mode.
With no active engine the exe writes through address 0xA4 and ours through the
same NULL mode, so that path is not run.
"""

CASE = {
    'name': 'CInfinity::UpdateLightning',
    'short': 'CInfinity::UpdateLightning',
    'exe': 0x5D1C00,
    'ours': ('map', '?UpdateLightning@CInfinity@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2A0,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'light_orig': 0x5CE960,
        'light_ours': ('map', '?GetGlobalLighting@CInfinity@@QAEIXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    import layout
    from machine import blk_alloc
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    ours = lambda cls, name: layout.our_offsets(ctx['pdb'], cls)[name][0]
    active, vid, tint = ((0x3C4, 4, 0xA4) if side == 'orig' else
                         (ours('CChitin', 'pActiveEngine'), ours('CWarp', 'pVidMode'),
                          ours('CVidMode', 'rgbGlobalTint')))
    chitin, engine, mode = blk_alloc(0x400), blk_alloc(0x40), blk_alloc(0x100)
    for block, size in ((chitin, 0x400), (engine, 0x40), (mode, 0x100)):
        accessor.poke(m, block, accessor.noise(size, block))
    accessor.poke(m, addrs['chitin_' + side], chitin.to_bytes(4, 'little'))
    accessor.poke(m, chitin + active, engine.to_bytes(4, 'little'))
    accessor.poke(m, engine + vid, mode.to_bytes(4, 'little'))
    accessor.stub(m, 'CInfinity::GetGlobalLighting', addrs['light_' + side], ret=inp['color'])
    m.at_end.append(lambda: ('video mode', [m.uc.mem_read(mode, 0x100).hex()]))
    m.at_end.append(lambda: ('rgbGlobalTint', [accessor.peek(m, mode + tint)]))
    return m


SETS = {
    'black': {'color': 0},
    'day': {'color': 0x00FFFFFF},
    'dusk': {'color': 0x00A0C0E0},
}
