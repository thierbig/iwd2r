"""0x424220 CBaldurChitin::MusicThreadMain(void* userInfo) -> void.

The music thread's pump loop, clone-shaped with c424180/c424260 (ours
src/CBaldurChitin.cpp MusicThreadMain override).  Listing
0x424220..0x42425b (exe, all boundaries verified) vs ours:

    CChitin::RegisterThread()                exe 0x424223 -> 0x78eba0 /
                                             ours ?RegisterThread@CChitin
    L_top: if (this->m_bExitMusicThread      [this+0x390] both sides
        [+0x390]) -> return (0x42425a)
    L_body: g = g_pChitin                    re-loaded EVERY pass -- the
        [0x8CF6D8 / ours map]                loop-back edge 0x424257 ->
                                             0x424239 skips both
                                             RegisterThread and the IAT
                                             reload at 0x424233
        CSoundMixer::UpdateMusic()           exe 0x424244 -> 0x7ac9b0 on
                                             g_pChitin+0x3C8 (cSoundMixer
                                             embed) / ours same via map
        SleepEx(25, FALSE)                   exe IAT [0x84733c] via edi
                                             (stdcall pop 8); ours cdecl
                                             ?SleepEx@@YAIIH@Z pop 0
                                             (c4297c0 rule) -- identical
                                             push order (0; 25), 0x42424d
        re-check [this+0x390] 0x42424f       je 0x424239 loop-back

Loop bounds are NOT static (exit is a pure read lane): every walk is
driven by PLANTED transitions -- machine.py stub 'flips' write the exit
byte on the SleepEx stub's nth firing (c424180 mechanism).  Three
bounded walks: exit pre-planted (RegisterThread only), flip on sleep #1,
flip on sleep #2.

Comparison surface = stub stream + flip writes (returns 'void' -- eax
differs by compiler tail, c42d860 rule).  `this` IS g_pChitin's target
(single-inheritance base at 0), so one chitin blk serves this + the
global; the UpdateMusic receiver g_pChitin+0x3C8 is comparable both
sides.  userInfo arg 0x2211 is never deref'd (exe ret 4 scalar).

Stub table: CChitin::RegisterThread real both sides; CSoundMixer::
UpdateMusic real both sides (receiver g_pChitin+0x3C8); kernel32!SleepEx
exe iat 0x84733c (stdcall pop 8) vs ours code cdecl pop 0, flips here.

Plants: exit byte [this+0x390] (exe dword load -- a low-byte plant
still reads nonzero; asserted live against ours' layout: CChitin+0x390
and the cSoundMixer embed 0x3C8), g_pChitin dword.

Expected verdicts: all three walks EQUAL -- same stub stream, same flip
write lanes, no other stores on either side.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
EXIT_REL = 0x390         # CChitin::m_bExitMusicThread
SM_REL = 0x3C8           # CChitin::cSoundMixer embed

CASE = {
    'name': 'CBaldurChitin::MusicThreadMain',
    'short': 'MusicThreadMain',
    'exe': 0x424220,
    'ours': ('map', '?MusicThreadMain@CBaldurChitin@@UAEXPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'rt': 0x78EBA0,
        'rt_ours': ('map', '?RegisterThread@CChitin@@QAEXXZ'),
        'um': 0x7AC9B0,
        'um_ours': ('map', '?UpdateMusic@CSoundMixer@@QAEXXZ'),
        'sleep': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        off = layout.our_offsets(pdb, 'CChitin')
        assert off['m_bExitMusicThread'][0] == EXIT_REL
        assert off['cSoundMixer'][0] == SM_REL

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    ui = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('userInfo', ui, 4, 'val')])

    exit_abs = this + EXIT_REL

    # -- plants ------------------------------------------------------------
    m.set_arg('userInfo', 0, struct.pack('<I', 0x2211))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', this))
    m.uc.mem_write(exit_abs, struct.pack('<B', inp['exit0']))

    # -- stubs -------------------------------------------------------------
    def flips(spec_list):
        return [{'nth': n, 'addr': exit_abs}
                for n, _w in inp.get(spec_list, ())]

    m.add_stub({'name': 'CChitin::RegisterThread', 'kind': 'code',
                'addr': a('rt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSoundMixer::UpdateMusic', 'kind': 'code',
                'addr': a('um'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'kernel32!SleepEx',
                'kind': 'iat' if side == 'orig' else 'code', 'addr': a('sleep'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 2,
                'pop': 8 if side == 'orig' else 0, 'default': {'ret': 0},
                'flips': flips('sleep_flips')})
    return m


W = dict(exit0=0, sleep_flips=[])

SETS = {
    # exit pre-planted: RegisterThread, one flag read, return
    'exit-planted': dict(W, exit0=1),
    # one full pass (UpdateMusic + SleepEx(25,0)); exit fires on sleep #1
    'sleep-exit': dict(W, sleep_flips=[(1, 'exit')]),
    # two full passes before the exit fires on sleep #2
    'sleep-twice': dict(W, sleep_flips=[(2, 'exit')]),
}
