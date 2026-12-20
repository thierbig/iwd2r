"""Case 0x790240: CChitin::InitializeServices (exe) vs the port.

exe 0x790240 / ours ?InitializeServices@CChitin@@UAEHPAUHWND__@@@Z
(virtual, int(HWND*) thiscall, ret 4).  Two-arm service construction:

    if ([esi+0x91C] != 0)   CVideo::Initialize3d(&this->vid (esi+0x7EA),
                                                 hWnd, byte [esi+0xE1], 0)
    else                    CVideo::Initialize(&this->vid (esi+0x7EA),
                                               hWnd, byte [esi+0xE1])
    edi = eax; if (edi == 0) return edi;
    chan = (uchar) this->GetNumberSoundChannels()   // virtual slot +0xB8
           -- exe `call [edx+0xB8]` 0x79028C + `and eax,0xFF`,
              ours `mov eax,[eax+0xB8]` / `call eax` + `movzx eax,al`
    CSoundMixer::Initialize(&this->mixer (esi+0x3C8), &this->wnd (esi+0x78),
                            0x10, chan)
    [esi+0x142] = 1
    return edi

Seams:
1.  The three callees and the virtual slot method are stubbed as
    COMPARED PAIRS at their real per-side addresses: exe literals
    (0x7BBaf0 CVideo::Initialize3d / 0x7952C0 CVideo::Initialize /
    0x7AB340 CSoundMixer::Initialize / 0x6A3C60 CChitin
    vtable+0xB8 = GetNumberSoundChannels, whose whole exe body is
    `xor al,al; ret`), ours by map symbol (?Initialize3d@CVideo@
    @QAEHPAUHWND__@@EH@Z 0x828600 via ILT 0x41a55a /
    ?Initialize@CVideo@@QAEHPAUHWND__@@E@Z 0x826250 via ILT 0x40bcc1 /
    ?Initialize@CSoundMixer@@QAEXPAVCWnd@@HH@Z 0x7d7430 via ILT
    0x4101e5 / ?GetNumberSoundChannels@CChitin@@UAEEXZ 0x49df40 via
    ILT 0x404011).  VC6 __thiscall is callee-cleanup, so pop ==
    4*nargs on both sides (no add esp after the call sites).
2.  The ctor stubs run "in place": they return this+0x7EA (the
    address the real ctor would hand back in eax, computed per set),
    so edi is a live pointer and the join arm executes.  The
    null-object set scripts ret 0 instead: both bodies then skip the
    virtual call, the mixer init and the [esi+0x142] flag, and the
    function returns 0.
3.  The fixture this blob carries no real vtable; both sides plant a
    fake one at this+0 with slot +0xB8 aimed at the per-side
    GetNumberSoundChannels stub address, so exe `call [edx+0xB8]`
    and ours `call eax` land on the same compared stub.
4.  Member offsets used by BOTH listings (ours verified at
    0x49e657/49e664/49e65e/49e697/49e6a0/49e6a9): +0x91C selector,
    +0xE1 mode byte, +0x7EA CVideo, +0x3C8 mixer, +0x78 CWnd,
    +0x142 flag.  No ours-only offsets are pinned.
"""

import struct

EXE_GNSC = 0x6A3C60       # exe CChitin vtable slot +0xB8 (xor al,al; ret)
EXE_INIT3D = 0x7BBAF0     # CVideo::Initialize3d(HWND*, uchar, int)
EXE_INIT2D = 0x7952C0     # CVideo::Initialize(HWND*, uchar)
EXE_SMIXINIT = 0x7AB340   # CSoundMixer::Initialize(CWnd*, int, bool)

CASE = {
    'name': 'CChitin::InitializeServices',
    'short': 'CVideo ctor arm, virtual channel count, CSoundMixer::Initialize',
    'exe': 0x790240,
    'ours': ('map', '?InitializeServices@CChitin@@UAEHPAUHWND__@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gnsc_orig': EXE_GNSC,
        'gnsc_ours': ('map', '?GetNumberSoundChannels@CChitin@@UAEEXZ'),
        'i3d_orig': EXE_INIT3D,
        'i3d_ours': ('map', '?Initialize3d@CVideo@@QAEHPAUHWND__@@EH@Z'),
        'ini_orig': EXE_INIT2D,
        'ini_ours': ('map', '?Initialize@CVideo@@QAEHPAUHWND__@@E@Z'),
        'smi_orig': EXE_SMIXINIT,
        'smi_ours': ('map', '?Initialize@CSoundMixer@@QAEXPAVCWnd@@HH@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    hwnd = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('hWnd', hwnd, 4, 'val')])
    m.set_arg('hWnd', 0, pack('<I', inp['hwnd']))
    m.uc.mem_write(this + 0x91C, pack('<I', inp['sel']))
    m.uc.mem_write(this + 0x0E1, pack('<B', inp['e1']))
    # fake CChitin vtable: slot +0xB8 = GetNumberSoundChannels (per side)
    vt = blk_alloc(0xC0)
    m.uc.mem_write(this, pack('<I', vt))
    m.uc.mem_write(vt + 0xB8, pack('<I', addrs['gnsc_' + side]))

    m.add_stub({'name': 'GetNumberSoundChannels', 'kind': 'code',
                'addr': addrs['gnsc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': [inp['chan']]})

    i3d = {'kind': 'code', 'addr': addrs['i3d_' + side]}
    ini = {'kind': 'code', 'addr': addrs['ini_' + side]}
    smi = {'kind': 'code', 'addr': addrs['smi_' + side]}

    # ctors run "in place" at this+0x7EA: stub returns that address
    # (what the real ctor hands back in eax); null set returns 0
    obj = 0 if inp.get('null_obj') else this + 0x7EA
    s = dict(i3d, name='CVideo::Initialize3d', conv='thiscall',
             nargs=3, pop=0xC, rets=[obj])
    m.add_stub(s)
    s = dict(ini, name='CVideo::Initialize', conv='thiscall',
             nargs=2, pop=8, rets=[obj])
    m.add_stub(s)
    # void; args (&this+0x78 CWnd*, 0x10, bool chan)
    s = dict(smi, name='CSoundMixer::Initialize', conv='thiscall',
             nargs=3, pop=0xC, default={'ret': 0})
    m.add_stub(s)
    return m


SETS = {
    # 3d arm: Initialize3d(hWnd, mode 3, 0), channels 2
    'sv-3d': dict(hwnd=0x00A51234, sel=1, e1=3, chan=2),  # lint: ok (opaque hWnd value, never dereferenced)
    # 2d arm: Initialize(hWnd, mode 0), channels 1
    'sv-2d': dict(hwnd=0x00A51234, sel=0, e1=0, chan=1),  # lint: ok (opaque hWnd value, never dereferenced)
    # ctor returns NULL: join skipped, flag NOT set, returns 0
    'sv-null': dict(hwnd=0x00A51234, sel=1, e1=3, chan=2, null_obj=True),  # lint: ok (opaque hWnd value, never dereferenced)
    # zero channels from the virtual (exe body xor al,al): flag still set
    'sv-nochan': dict(hwnd=0x00A51234, sel=0, e1=2, chan=0),  # lint: ok (opaque hWnd value, never dereferenced)
}
