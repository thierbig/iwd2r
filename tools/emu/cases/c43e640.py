"""0x43E640 CBaldurProjector::CBaldurProjector()

The base constructor, the font's calls and SetVideoMode are stubbed and
recorded; the two keys and the resource names are built for real, and the
Bink library is a fixture whose entry points a set can leave out.

Read from the exe:
  0x43e6cd  +0x106 and the key flags cleared, SetVideoMode(0), the keys space
            (0x20) and escape (0x1B)
  0x43e776  font NORMAL (field_2EC of the chitin, 1), white on 0, registered
  0x43e7bc  +0x65A = 4; every Bink pointer cleared; +0x69E = 1
  0x43e835  LoadLibrary("binkw32"), then thirteen entry points in this order
  0x43e947  one of them missing: the library is freed and its handle cleared,
            the pointers that were found stay
"""

import lib_model
from vid_small import object_case, p32, side_addr, small

_FN = {
    'base': (0x4277C0, '??0CBaldurEngine@@QAE@XZ'),
    'font': (0x792CA0, '??0CVidFont@@QAE@XZ'),
    'mode': (0x7B54D0, '?SetVideoMode@CWarp@@QAEHH@Z'),
    'fontres': (0x793170, '?SetResRef@CVidFont@@QAEXABVCResRef@@HH@Z'),
    'color': (0x7930F0, '?SetColor@CVidFont@@QAEXIIH@Z'),
    'register': (0x7A05A0, '?RegisterFont@CVidFont@@QAEHXZ'),
    'library': (0x8472B8, '?LoadLibraryA@@YAPAUHINSTANCE__@@PBD@Z'),
    'symbol': (0x8472BC, '?GetProcAddress@@YAP6GHXZPAUHINSTANCE__@@PBD@Z'),
    'unlibrary': (0x8472C0, '?FreeLibrary@@YAHPAUHINSTANCE__@@@Z'),
    'chitin': (0x8CF6D8, '?g_pChitin@@3PAVCChitin@@A'),
}
CASE = small('CBaldurProjector::CBaldurProjector', 0x43E640, '??0CBaldurProjector@@QAE@XZ',
             'CBaldurProjector', 0x6A2, 'ptr', extra={
                 **lib_model.extra('cstring', 'mem_ours'),
                 **{k: v[0] for k, v in _FN.items()},
                 **{k + '_ours': ('map', v[1]) for k, v in _FN.items()},
             })
CASE['vptr_norm'] = True
SYMBOLS = ('_BinkOpen@8', '_BinkDDSurfaceType@4', '_BinkDoFrame@4', '_BinkCopyToBuffer@28',
           '_BinkNextFrame@4', '_BinkClose@4', '_BinkGetSummary@8', '_BinkSetSoundOnOff@8',
           '_BinkWait@4', '_BinkGetError@0', '_BinkSetVolume@12', '_BinkOpenDirectSound@4',
           '_BinkSetSoundSystem@8')


def fixture(m, side, inp, addrs, this, alloc):
    a = lambda n: side_addr(addrs, side, n)
    exe = side == 'orig'
    lib = lib_model.Lib(m, side, addrs)
    chitin = alloc(0x400)
    m.uc.mem_write(a('chitin'), p32(chitin))
    m.uc.mem_write(chitin + 0x2EC, p32(0x5C))

    def record(name, key, nargs, action=None, kernel=False, **more):
        conv = 'thiscall' if not kernel else 'stdcall' if exe else 'cdecl'
        spec = {'name': name, 'kind': 'iat' if kernel and exe else 'code', 'addr': a(key),
                'conv': conv, 'nargs': nargs, 'pop': 0 if conv == 'cdecl' else 4 * nargs,
                'arg_masks': [None] * (nargs + (conv == 'thiscall'))}
        if action:
            spec['action'] = action
        m.add_stub({**spec, **more})

    record('CBaldurEngine::CBaldurEngine', 'base', 0, ret='ecx')
    record('CVidFont::CVidFont', 'font', 0, ret='ecx')
    record('CWarp::SetVideoMode', 'mode', 1, ret=1)
    record('CVidFont::SetResRef', 'fontres', 3, lambda _m, args: (
        0, [args[0] - this, bytes(m.uc.mem_read(args[1], 8)), args[2], args[3]]))
    record('CVidFont::SetColor', 'color', 3)
    record('CVidFont::RegisterFont', 'register', 0, ret=1)
    record('LoadLibraryA', 'library', 1, lambda _m, args: (
        inp.get('library', 0xB000), [lib.chars(args[0])]), kernel=True)

    def symbol(_m, args):
        name = lib.chars(args[1]).decode()
        found = 0 if name in inp.get('missing', ()) else 0xB100 + SYMBOLS.index(name)
        return found, [args[0], name]

    record('GetProcAddress', 'symbol', 2, symbol, kernel=True)
    record('FreeLibrary', 'unlibrary', 1, kernel=True)

    if exe:
        # Both sides build each key as a CKeyInfo temporary and copy its first
        # 8 bytes (two dwords) into m_pVirtualKeys[i], so the struct's PADDING
        # byte (temp+7, never written by CKeyInfo::CKeyInfo 0x7b5600 -- it only
        # stores +0..+6) rides along as uninitialized stack residue.  Exe temp
        # lives at [esp+0x20] (lea ecx,[esp+0x20] at 0x43e6f1; dword copies at
        # 0x43e713/0x43e732) and reads zeroed emu stack (0x00); ours' temp sits
        # at ebp-0x18 where the ctor prologue spill `mov [ebp-0x14],ebx` at
        # 0x4988e0 (ebx = this = 0x12000000) leaves 0x12 at temp+7, and its
        # dword copies at 0x4989da/0x4989f8 carry that byte into this+0x11d /
        # this+0x125.  Same semantics both sides; only the residue differs, so
        # plant the identical residue byte into the exe temp.  Key bytes
        # (keyCode/delay/rate at temp+4..+6) still compare by value.
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import UC_X86_REG_ESP

        def _pad_residue(uc, address, size, ud):
            if address == 0x43E6F1:
                uc.mem_write(uc.reg_read(UC_X86_REG_ESP) + 0x27, b'\x12')

        m.uc.hook_add(UC_HOOK_CODE, _pad_residue, begin=0x43E6F1, end=0x43E6F1)


build = object_case(0x6A2, fixture=fixture)

SETS = {
    'all-found': dict(),
    'no-library': dict(library=0),
    **{f'no{name.split("@")[0].lower()}': dict(missing=(name,)) for name in SYMBOLS},
    'none-found': dict(missing=SYMBOLS),
}
