"""0x43F230 CBaldurProjector::PlayMovieInternal(cResRef, bAsynchThread)

Opens one movie, under the chitin's lock.  The CResRef compares run for real
on both sides; strings are modelled (lib_model), and the file lookup, the
played list, the profile read and the engine switch are stubbed and recorded.

Read from the exe:
  0x43f268  an empty name does nothing
  0x43f27e  an open movie is closed and its file name cleared
  0x43f2a9  +0x144 = 1, +0x145 = 0; the name is kept at +0x652 also when no
            file is found, which sets +0x145 (0x43f419)
  0x43f2f7  BISLOGO: it and WOTC go to the played list
  0x43f336  INTRO, MIDDLE, END: +0x144 = 0; +0x145 = 1 when the profile's
            [Movies] key of that name is set; then the played list
  0x43f366  CREDITS, ECREDIT: +0x145 = 1
  0x43f3f9  the projector already active: deactivated and activated, else
            SelectEngine(this)
"""

import lib_model
from vid_small import object_case, p32, side_addr, small

_FN = {
    'enter': (0x8472CC, '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'leave': (0x8472C8, '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'resolve': (0x43F060, '?ResolveMovieFileName@CBaldurProjector@@QAEHABVCResRef@@AAVCString@@@Z'),
    'played': (0x4268F0, '?AddPlayedMovie@CBaldurChitin@@QAEXABVCResRef@@@Z'),
    'profile': (0x847310, '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
    'chitin': (0x8CF6D8, '?g_pChitin@@3PAVCChitin@@A'),
    'baldur': (0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
}
CASE = small('CBaldurProjector::PlayMovieInternal', 0x43F230,
             '?PlayMovieInternal@CBaldurProjector@@QAEXABVCResRef@@H@Z', 'CBaldurProjector',
             0x6A2, 'void', extra={
                 **lib_model.extra('cstring', 'crt', 'mem_ours'),
                 **{k: v[0] for k, v in _FN.items()},
                 **{k + '_ours': ('map', v[1]) for k, v in _FN.items()},
             })


def fixture(m, side, inp, addrs, this, alloc):
    a = lambda n: side_addr(addrs, side, n)
    w = m.uc.mem_write
    exe = side == 'orig'
    lib = lib_model.Lib(m, side, addrs)
    if not exe:
        import layout
        from pathlib import Path
        ch = layout.our_offsets(Path(m.pe.path).with_suffix('.pdb'), 'CChitin')
        assert (ch['pActiveEngine'][0], ch['field_3AC'][0]) == (0x3C4, 0x3AC)
    chitin, vtable, bvtable, name = alloc(0x400), alloc(0x400), alloc(0x400), alloc(8)
    w(a('chitin'), p32(chitin))
    w(a('baldur'), p32(chitin))
    w(chitin, p32(bvtable))
    w(chitin + 0x3C4, p32(this if inp.get('active') else 0x770))
    w(name, inp['movie'].ljust(8, b'\0'))
    m.set_arg('name', 0, p32(name))
    w(this, p32(vtable))
    w(this + 0x64A, p32(0xB1 if inp.get('open') else 0))
    w(this + 0x64E, p32(lib.new_chars(b'OLD.BIK')))
    w(this + 0x652, b'OLDMOVIE')
    w(this + 0x672, p32(vtable + 0x210))

    def record(name_, addr, conv, nargs, action=None, **more):
        conv = more.pop('conv', conv)  # side kernels override (iat stdcall vs code cdecl)
        spec = {'name': name_, 'kind': 'code', 'addr': addr, 'conv': conv, 'nargs': nargs,
                'pop': 0 if conv == 'cdecl' else 4 * nargs,
                'arg_masks': [None] * (nargs + (conv == 'thiscall'))}
        if action:
            spec['action'] = action
        m.add_stub({**spec, **more})

    # no 'conv' here: record() takes it positionally and a kwarg clash raises at bind time
    kernel = lambda pop: {'kind': 'iat', 'pop': pop} if exe else {'kind': 'code', 'pop': 0}

    def text(ptr):
        return bytes(m.uc.mem_read(ptr, 8)).split(b'\0')[0]

    lock = lambda _m, args: (0, [args[0] - chitin])
    record('EnterCriticalSection', a('enter'), 'cdecl', 1, lock, **kernel(4))
    record('LeaveCriticalSection', a('leave'), 'cdecl', 1, lock, **kernel(4))

    def resolve(_m, args):
        if inp.get('found', 1):
            lib.put(args[2], b'D:\\MOVIES\\NEW.BIK')
        return inp.get('found', 1), [args[0] - this, text(args[1]), lib.get(args[2])]

    record('ResolveMovieFileName', a('resolve'), 'thiscall', 2, resolve)
    record('AddPlayedMovie', a('played'), 'thiscall', 1,
           lambda _m, args: (0, [args[0] - chitin, text(args[1])]))
    ini = lib.new_chars(b'.\\icewind2.ini')
    w(bvtable + 0xA0, p32(bvtable + 0x200))
    record('GetIniFileName', bvtable + 0x200, 'thiscall', 0, default={'ret': ini})
    record('GetPrivateProfileIntA', a('profile'), 'cdecl', 4,
           lambda _m, args: (inp.get('key', 0), [lib.chars(args[0]), lib.chars(args[1]), args[2],
                                                 lib.chars(args[3])]), **kernel(16))
    for slot, name_, nargs in ((0x14, 'EngineActivated', 0), (0x18, 'EngineDeactivated', 0),
                               (0x2C, 'SelectEngine', 1)):
        w(vtable + slot, p32(vtable + 0x200 + slot))
        record(name_, vtable + 0x200 + slot, 'thiscall', nargs)
    w(vtable + 0x210, b'\x90')
    record('BinkClose', vtable + 0x210, 'stdcall', 1)


build = object_case(0x6A2, args=('name', 'thread'), fixture=fixture)


def movie(name, **more):
    # key 'movie', NOT 'name': object_case p32()s every set key named in
    # args=('name','thread'), and the CResRef is bytes, not a dword
    return dict(dict(movie=name, thread=0), **more)


SETS = {
    'empty': movie(b'', open=1),
    'plain': movie(b'DREAM1'),
    'plain-open': movie(b'DREAM1', open=1),
    'plain-active': movie(b'DREAM1', active=1),
    'not-found': movie(b'DREAM1', found=0, open=1),
    'credits-not-found': movie(b'CREDITS', found=0),
    'bislogo': movie(b'BISLOGO'),
    'wotc': movie(b'WOTC'),
    'intro': movie(b'INTRO'),
    'intro-seen': movie(b'INTRO', key=1),
    'middle-seen': movie(b'MIDDLE', key=2),
    'middle': movie(b'MIDDLE', active=1),
    'end': movie(b'END'),
    'end-seen': movie(b'END', key=1),
    'credits': movie(b'CREDITS'),
    'ecredit': movie(b'ECREDIT'),
    'lower-case': movie(b'intro', key=1),
    'eight-letters': movie(b'LONGNAME', thread=1),
}
