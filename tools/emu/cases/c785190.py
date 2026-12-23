"""CDimm::UncompressDirectory (exe 0x785190) - BOOL thiscall(const CString&
sTempDir, const CString& sSaveDir), ret 8: unpacks a save into the temp folder.

Runs on the model file system of tools/emu/lib_model.py, so each set is a temp
folder plus an archive, and what is compared is the effects: the file names
found, deleted, opened, read, written and removed, the bytes that travel, the
allocation sizes and the return value.

The arms, in listing order:
  0x785243  trailing backslash of the save folder cut
  0x785282  folder part cut
  0x7852E3  leading digits counted; cut with their '-' when it follows them
  0x78536F  alias not found -> the name itself
  0x7853C9  no file in the temp folder -> FALSE (0x7856AA)
  0x7853DB  the sweep: directories stay; so do the two archive names (compared
            without case, 0x7E8182), "ICEWIND2.G*", *bmp, WORLDMAP.WMP; and
            EXPMAP.WMP compared WITH case (0x7E9A30)
  0x78554D  open <save>.SAV, else ICEWIND2.SAV, else FALSE (TRUE for
            "default.SAV", with case)
  0x785691  signature, 8 characters without case
  0x78574C  one member per turn; 0x785974 output cannot be created
  0x7857F5  buffers grow when the member is larger than any before, to at least
            0xFFFF (0x78581F)
  0x7858A8  inflate error: -5 doubles the target and tries once more, anything
            else ends the unpacking with FALSE
  0x785A80  the archives are removed, also after an error

Not driven: the operator-new-returned-NULL exits (0x78597B, 0x785A53).  Both
runtimes throw instead of returning NULL.
"""
import struct
import zlib

import lib_model

CASE = {
    'name': 'CDimm::UncompressDirectory',
    'short': 'CDimm::UncompressDirectory',
    'exe': 0x785190,
    'ours': ('map', '?UncompressDirectory@CDimm@@QAEHABVCString@@0@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,                # file contents look like pointers
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        **lib_model.extra('cstring', 'crt', 'cfile', 'cfile_static', 'win32', 'mem',
                          'uncompress', 'alias', without=('s_ctor_copy', 's_append', 's_compare')),
    },
    'returns': 'u32',
}


def member(name, data, size=None, packed=None):
    packed = zlib.compress(data) if packed is None else packed
    return (struct.pack('<I', len(name) + 1) + name + b'\0'
            + struct.pack('<II', len(data) if size is None else size, len(packed)) + packed)


def noise(n):
    """n bytes that deflate cannot shrink."""
    out, x = bytearray(), 12345
    for _ in range(n):
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        out.append(x >> 16 & 0xFF)
    return bytes(out)


SIG = b'SAV V1.0'
SMALL = SIG + member(b'AR1000.are', b'area' * 20) + member(b'foo.sto', b'store')
STALE = {'T\\old.are': b'x'}

SETS = {
    # the usual load: numbered save folder, archive named after the folder
    'load': dict(save=b'S\\000000012-My Save', files={'T\\My Save.SAV': SMALL, **STALE}),
    # everything the sweep must keep, and the near misses it must delete
    'sweep': dict(save=b'S\\000000012-My Save', dirs=['T\\sub', 'T\\sub.are'], files={
        'T\\MY SAVE.sav': SMALL, 'T\\Icewind2.sav': b'main', 'T\\icewind2.gam': b'g',
        'T\\ICEWIND2.G2': b'g', 'T\\ICEWIND2.GAX': b'g', 'T\\ICEWIND.GAM': b'g',
        'T\\portrt0.bmp': b'p', 'T\\portrt1.BMP': b'p', 'T\\bmp': b'p', 'T\\a.bm': b'p',
        'T\\worldmap.wmp': b'w', 'T\\worldmap.wmpx': b'w', 'T\\worldmap.wm': b'w',
        'T\\EXPMAP.WMP': b'e', 'T\\Expmap.wmp': b'e', 'T\\EXPMAP.WMPX': b'e',
        'T\\My Save.SAVX': b's', **STALE}),
    # only the main archive
    'main': dict(save=b'S\\1-x', files={'T\\ICEWIND2.SAV': SMALL, **STALE}),
    # both: the save's own wins, both removed
    'both': dict(save=b'S\\1-x', files={'T\\ICEWIND2.SAV': SMALL, 'T\\x.SAV': SIG}),
    # no archive
    'none': dict(save=b'S\\1-x', files=STALE),
    'none-default': dict(save=b'S\\default', files=STALE),
    'none-default-case': dict(save=b'S\\DEFAULT', files=STALE),
    # empty temp folder: the find itself fails
    'empty-temp': dict(save=b'S\\default', files={}),
    'only-dirs': dict(save=b'S\\default', files={}, dirs=['T\\sub']),
    # save folder spellings
    'name-slash-end': dict(save=b'S\\12-x\\', files={'T\\x.SAV': SMALL}),
    'name-bare': dict(save=b'x', files={'T\\x.SAV': SMALL}),
    'name-bare-slash': dict(save=b'x\\', files={'T\\x.SAV': SMALL}),
    'name-digits': dict(save=b'S\\123', files={'T\\123.SAV': SMALL}),
    'name-digits-dash': dict(save=b'S\\123-', files={'T\\.SAV': SMALL}),
    'name-digits-text': dict(save=b'S\\12a-b', files={'T\\12a-b.SAV': SMALL}),
    'name-dash-first': dict(save=b'S\\-5-b', files={'T\\-5-b.SAV': SMALL}),
    'name-two-dashes': dict(save=b'S\\5-6-b', files={'T\\6-b.SAV': SMALL}),
    'name-char-edges': dict(save=b'S\\0/9-b', files={'T\\0/9-b.SAV': SMALL}),
    'name-colon': dict(save=b'S\\09:-b', files={'T\\09:-b.SAV': SMALL}),
    'name-empty': dict(save=b'', files={'T\\.SAV': SMALL}),
    'name-slash': dict(save=b'\\', files={'T\\.SAV': SMALL}),
    # temp folder through the alias list
    'alias': dict(temp=b'hd0:\\temp\\', alias={'hd0:\\temp\\': 'T\\'}, save=b'S\\1-x',
                  files={'T\\x.SAV': SMALL, **STALE}),
    # signature
    'sig-lower': dict(save=b'S\\1-x', files={'T\\x.SAV': b'sav v1.0' + SMALL[8:]}),
    'sig-bad': dict(save=b'S\\1-x', files={'T\\x.SAV': b'SAV V1.1' + SMALL[8:]}),
    'no-members': dict(save=b'S\\1-x', files={'T\\x.SAV': SIG}),
    # an output that cannot be created stops the unpacking; archives still go
    'deny-first': dict(save=b'S\\1-x', files={'T\\x.SAV': SMALL}, deny=['T\\AR1000.are']),
    'deny-second': dict(save=b'S\\1-x', files={'T\\x.SAV': SMALL}, deny=['T\\foo.sto']),
    # buffers: reuse, floor, growth, and a packed form larger than the data
    'grow': dict(save=b'S\\1-x', files={'T\\x.SAV': SIG + member(b'a', b'a' * 100)
                                       + member(b'b', b'b' * 0xFFFF)
                                       + member(b'c', b'c' * 0x10000)
                                       + member(b'd', b'd' * 0x12345) + member(b'e', b'')}),
    'grow-noise': dict(save=b'S\\1-x', files={'T\\x.SAV': SIG + member(b'a', noise(70000))}),
    # inflate results
    'unc-bad': dict(save=b'S\\1-x', files={
        'T\\x.SAV': SIG + member(b'a', b'data', packed=b'not zlib') + member(b'b', b'data')}),
    'unc-small': dict(save=b'S\\1-x', files={
        'T\\x.SAV': SIG + member(b'a', b'data' * 9, size=8) + member(b'b', b'data')}),
    'unc-retry': dict(save=b'S\\1-x', unc=[-5, 0], files={
        'T\\x.SAV': SIG + member(b'a', b'data' * 9, size=8) + member(b'b', b'data')}),
    'unc-retry-noise': dict(save=b'S\\1-x', unc=[-5, 0], files={
        'T\\x.SAV': SIG + member(b'a', noise(140000), size=8)}),
    'unc-retry-bad': dict(save=b'S\\1-x', unc=[-5, -3], files={
        'T\\x.SAV': SIG + member(b'a', b'data') + member(b'b', b'data')}),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    this = blk_alloc(CASE['this_size'])
    temp, save, chitin = blk_alloc(4), blk_alloc(4), blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sTempDir', temp, 4, 'ref'), ('sSaveDir', save, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs, files=inp['files'], dirs=inp.get('dirs', ()),
                        alias=inp.get('alias'), deny=inp.get('deny', ()),
                        uncompress=inp.get('unc', ()))
    m.uc.mem_write(temp, struct.pack('<I', lib.new_chars(inp.get('temp', b'T\\'))))
    m.uc.mem_write(save, struct.pack('<I', lib.new_chars(inp['save'])))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    return m
