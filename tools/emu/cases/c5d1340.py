"""Differential case for CInfinity::CallLightning (exe 0x5D1340;
evidence docs/evidence/5D1340.md).

  5d1340  mov edx,DWORD PTR [esp+0x8]
  5d1344  mov eax,0x1
  5d1349  mov DWORD PTR [ecx+0x19c],eax
  5d134f  mov DWORD PTR [ecx+0x148],eax
  5d1355  mov eax,DWORD PTR [esp+0x4]
  5d1359  mov DWORD PTR [ecx+0x150],eax
  5d135f  mov DWORD PTR [ecx+0x154],edx
  5d1365  mov DWORD PTR [ecx+0x14c],0x1e
  5d136f  ret 0x8

Starts a lightning strike: both flags TRUE, the point as given, 30 frames.
"""

CASE = {
    'name': 'CInfinity::CallLightning',
    'short': 'CInfinity::CallLightning',
    'exe': 0x5D1340,
    'ours': ('map', '?CallLightning@CInfinity@@QAEXHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2A0,
    'members': ('m_bStartLightning', 'bRenderCallLightning', 'nRenderLightningTimer', 'cLightningPoint'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('x', inp['x']), ('y', inp['y'])])
    off = ctx['off'][side]
    m.at_end.append(lambda: ('strike', [accessor.peek(m, m.this_addr + off[n] + d) for n, d in (
        ('m_bStartLightning', 0), ('bRenderCallLightning', 0), ('nRenderLightningTimer', 0),
        ('cLightningPoint', 0), ('cLightningPoint', 4))]))
    return m


SETS = {
    'origin': {'x': 0, 'y': 0},
    'point': {'x': 1234, 'y': 567},
    'negative': {'x': -5, 'y': -70000},
}
