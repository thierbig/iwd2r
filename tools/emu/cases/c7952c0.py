"""0x7952C0 CVideo::Initialize(hWnd, bFullscreen)

Opens DirectDraw.  The interfaces are fixtures that record their calls with
decoded arguments, and EnumDisplayModes plays the callback's part by writing
the refresh rates of the set.

Read from the exe:
  0x7952e2  a null window: FALSE before anything is touched
  0x7952fb  DirectDrawCreate into +0x142; a failure is FALSE
  0x795324  fullscreen: SetCooperativeLevel(hWnd, 0x11).  Its six known errors
            show the exclusive mode message and return FALSE
  0x795411  +0x162 and +0x163 set; EnumDisplayModes with flag 1, refresh rates
  0x795467  CVideo::FPS = the highest of the three rates, at least 60
  0x79550a  window: SetCooperativeLevel(NULL, 8), +0x162 and +0x163 cleared,
            EnumDisplayModes with flag 0, a clipper on the window
  0x7954a0  a current mode is activated again, then CVidBlitter::Init and
            field_E6 cleared
"""

import struct

import lib_model
from vid_small import com_stub, object_case, p32, side_addr, small

CASE = small('CVideo::Initialize', 0x7952C0, '?Initialize@CVideo@@QAEHPAUHWND__@@E@Z',
             'CVideo', 0x168, 'u32', extra={
                 **lib_model.extra('cstring', 'mem_ours'),
                 'chitin': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
                 'create': 0x7DE132,
                 'create_ours': ('map', '?DirectDrawCreate@@YAHPAUGUID@@PAPAVIDirectDraw@@PAX@Z'),
                 'load': 0x800599, 'load_ours': ('map', '?LoadStringA@CString@@QAEHI@Z'),
                 'box': 0x8474E8, 'box_ours': ('map', '?MessageBoxA@@YAHPAUHWND__@@PBD1I@Z'),
                 'game': 0x8FB944, 'game_ours': ('map', '?m_sGameName@CChitin@@2VCString@@A'),
                 'init': 0x7B6960, 'init_ours': ('map', '?Init@CVidBlitter@@QAEXXZ'),
                 'assert': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
                 'fps': 0x8BA318, 'fps_ours': ('map', '?FPS@CVideo@@2IA'),
                 'w': 0x8BA31C, 'w_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
                 'h': 0x8BA31E, 'h_ours': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
             })
CASE['image'] = [{'name': 'CVideo::FPS', 'orig': 0x8BA318,
                  'ours': ('map', '?FPS@CVideo@@2IA'), 'size': 4}]


def fixture(m, side, inp, addrs, this, alloc):
    a = lambda n: side_addr(addrs, side, n)
    stdcall = side == 'orig'
    lib = lib_model.Lib(m, side, addrs)
    m.uc.mem_write(this, b'\0' * 0x168)
    m.uc.mem_write(this + 0x162, bytes([inp.get('was', 0x55)] * 2))
    m.uc.mem_write(a('w'), struct.pack('<2H', 1024, 768) if stdcall else struct.pack('<H', 1024))
    m.uc.mem_write(a('h'), struct.pack('<H', 768))
    draw, draw2, clipper, mode, chitin = (alloc(8) for _ in range(5))

    def create(mach, args):
        assert args[0] == 0 and args[2] == 0
        if inp.get('create', 0) == 0:
            mach.uc.mem_write(args[1], p32(draw))
        return inp.get('create', 0), [mach._norm(args[1]), args[1] - this]

    m.add_stub({'name': 'DirectDrawCreate', 'kind': 'code', 'addr': a('create'),
                'conv': 'stdcall' if stdcall else 'cdecl', 'nargs': 3,
                'pop': 12 if stdcall else 0, 'action': create})

    def query(mach, args):
        mach.uc.mem_write(args[2], p32(draw2))
        return inp.get('query', 0), [bytes(mach.uc.mem_read(args[1], 16)), args[2] - this]

    def enum(mach, args):
        assert args[4] == addrs_callback(side)
        desc = struct.unpack('<27I', mach.uc.mem_read(args[2], 0x6C))
        mach.uc.mem_write(this + 0x108, struct.pack('<3I', *inp.get('rates', (0, 0, 60))))
        return 0, [args[1], desc, args[3] - this]

    def addrs_callback(_side):
        return addrs['enum_' + side]

    def make_clipper(mach, args):
        mach.uc.mem_write(args[2], p32(clipper))
        return inp.get('clipper', 0), [args[1], args[2] - this, args[3]]

    vt = [alloc(0x400) for _ in range(5)]
    com_stub(m, side, draw, vt[0], (0x14, 3), 'SetCooperativeLevel', 2, inp.get('level', 0))
    com_stub(m, side, draw, vt[0], (0, 0), 'QueryInterface', 2, action=query)
    com_stub(m, side, draw2, vt[1], (8, 8), 'EnumDisplayModes', 4, action=enum)
    com_stub(m, side, draw2, vt[1], (4, 11), 'CreateClipper', 3, action=make_clipper)
    com_stub(m, side, clipper, vt[2], (8, 2), 'SetHWnd', 2, inp.get('sethwnd', 0))
    com_stub(m, side, clipper, vt[2], (2, 1), 'Release', 0)

    def virtual(obj, table, slot, name, nargs, ret):
        m.uc.mem_write(obj, p32(table))
        m.uc.mem_write(table + slot, p32(table + 0x200))
        m.add_stub({'name': name, 'kind': 'code', 'addr': table + 0x200, 'conv': 'thiscall',
                    'nargs': nargs, 'pop': 4 * nargs, 'arg_masks': [None] * (nargs + 1),
                    'ret': ret})

    virtual(mode, vt[3], 0x5C, 'CVidMode::ActivateVideoMode', 3, 1)
    virtual(chitin, vt[4], 0x10, 'CChitin::GetIDSExclusiveMode', 0, 0x1234)
    m.uc.mem_write(a('chitin'), p32(chitin))
    m.uc.mem_write(this + 0x15E, p32(mode if inp.get('mode') else 0))
    m.uc.mem_write(a('game'), p32(lib.new_chars(b'Icewind Dale II')))

    def load(_mach, args):
        lib.put(args[0], b'Exclusive mode failed')
        return 1, [args[1]]

    def box(_mach, args):
        return 1, [args[0], lib.chars(args[1]), lib.chars(args[2]), args[3]]

    m.add_stub({'name': 'CString::LoadString', 'kind': 'code', 'addr': a('load'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'action': load})
    m.add_stub({'name': 'MessageBoxA', 'kind': 'iat' if stdcall else 'code', 'addr': a('box'),
                'conv': 'stdcall' if stdcall else 'cdecl', 'nargs': 4,
                'pop': 16 if stdcall else 0, 'action': box})
    m.add_stub({'name': 'CVidBlitter::Init', 'kind': 'code', 'addr': a('init'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [None]})
    # the line numbers and file names of the two builds never agree
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a('assert'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})


CASE['extra'].update(enum_orig=0x794F10,
                     enum_ours=('map', '?EnumDisplayModesCallback@@YGHPAUDDSURFACEDESC@@PAX@Z'))
build = object_case(0x168, args=('hwnd', 'full'), fixture=fixture)

FULL = dict(hwnd=0x770, full=1)
WINDOW = dict(hwnd=0x770, full=0)
SETS = {
    'no-window': dict(hwnd=0, full=1),
    'create-fails': dict(FULL, create=0x80004005),
    'fullscreen': FULL,
    'fullscreen-with-mode': dict(FULL, mode=1),
    'rates-16': dict(FULL, rates=(85, 60, 75)),
    'rates-24': dict(FULL, rates=(60, 85, 75)),
    'rates-32': dict(FULL, rates=(60, 75, 85)),
    'rates-low': dict(FULL, rates=(50, 59, 43)),
    'window': WINDOW,
    'window-after-fullscreen': dict(WINDOW, was=1, mode=1),
    'window-clipper-fails': dict(WINDOW, clipper=0x80004005),
    'window-sethwnd-fails': dict(WINDOW, sethwnd=0x80004005),
    'window-level-fails': dict(WINDOW, level=0x80004005),
    'query-fails': dict(FULL, query=0x80004002),
    **{f'level-{code & 0xFFFFFFFF:x}': dict(FULL, level=code) for code in
       (0x88760082, 0x80070057, 0x88760245, 0x8007000E, 0x8876023A, 0x8876023B)},
    'level-other': dict(FULL, level=0x80004005),
}
