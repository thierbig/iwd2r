"""Differential case for CWarp::CWarp (exe 0x7B53C0;
evidence docs/evidence/7B53C0.md).

  7b53c0  push 0xffffffff
  7b53c2  push 0x8459e8
  7b53c7  mov eax,fs:0x0
  7b53cd  push eax
  7b53ce  mov DWORD PTR fs:0x0,esp
  7b53d5  push ecx
  7b53d6  push esi
  7b53d7  mov esi,ecx
  7b53d9  mov DWORD PTR [esp+0x4],esi
  7b53dd  push 0xa
  7b53df  lea ecx,[esi+0xc]
  7b53e2  mov DWORD PTR [esp+0x14],0x0
  7b53ea  call 0x7fbdcd
  7b53ef  mov DWORD PTR [esi],0x85e710
  7b53f5  mov DWORD PTR [esi+0x8],0x0
  7b53fc  mov DWORD PTR [esi+0x4],0x0
  7b5403  mov eax,ds:0x8cf6d8
  7b5408  mov ds:0x906908,eax
  7b540d  lea ecx,[eax+0x542]
  7b5413  lea edx,[eax+0x3c8]
  7b5419  add eax,0x7ea
  7b541e  mov DWORD PTR ds:0x906900,ecx
  7b5424  mov ecx,DWORD PTR [esp+0x8]
  7b5428  mov ds:0x906904,eax
  7b542d  mov eax,esi
  7b542f  mov DWORD PTR ds:0x9068fc,edx
  7b5435  pop esi
  7b5436  mov DWORD PTR fs:0x0,ecx
  7b543d  add esp,0x10
  7b5440  ret

Clears pLastEngine and pVidMode, builds an empty timer list (block size 10) and
points the four static members at g_pChitin and its dimm, video and sound mixer.
The list constructor runs for real on both sides; vtable stores are left out by
the vptr lane.
"""

CASE = {
    'name': 'CWarp::CWarp',
    'short': 'CWarp::CWarp',
    'exe': 0x7B53C0,
    'ours': ('map', '??0CWarp@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CWarp',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'pChitin_orig': 0x906908,
        'pChitin_ours': ('map', '?pChitin@CWarp@@2PAVCChitin@@A'),
        'pDimm_orig': 0x906900,
        'pDimm_ours': ('map', '?pDimm@CWarp@@2PAVCDimm@@A'),
        'pVideo_orig': 0x906904,
        'pVideo_ours': ('map', '?pVideo@CWarp@@2PAVCVideo@@A'),
        'pSoundMixer_orig': 0x9068FC,
        'pSoundMixer_ours': ('map', '?pSoundMixer@CWarp@@2PAVCSoundMixer@@A'),
    },
    'vptr_norm': True,
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    import layout
    chitin = 0x12345000                    # only its address is used
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'])
    accessor.poke(m, addrs['chitin_' + side], chitin.to_bytes(4, 'little'))
    ours = lambda name: layout.our_offsets(ctx['pdb'], 'CChitin')[name][0]
    dimm, video, mixer = ((0x542, 0x7EA, 0x3C8) if side == 'orig' else
                          (ours('cDimm'), ours('cVideo'), ours('cSoundMixer')))
    for name, off in (('pChitin', 0), ('pDimm', dimm), ('pVideo', video), ('pSoundMixer', mixer)):
        m.at_end.append(lambda n=name, o=off: (
            f'CWarp::{n}', [accessor.peek(m, addrs[f'{n}_{side}']) - chitin - o]))
    return m


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
