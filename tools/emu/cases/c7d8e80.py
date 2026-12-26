"""0x7D8E80 InitOpenGL(HINSTANCE hOpenGL) -> void.

The OpenGL import-table builder (survey row; ours src/CChitin3d.cpp:2061,
"0x7D8E80", called once from CChitin3d init at src/CChitin3d.cpp:2044):
resolves 41 GL/wgl entry points by name through kernel32 GetProcAddress
(exe IAT slot 0x8472bc; ours the statically-linked iwd2r_platform
win32_stubs shim ?GetProcAddress@@YAP6GHXZPAUHINSTANCE__@@PBD@Z) and
stores every result into the CChitin3d (wgl, 4) / CVideo3d (gl, 37)
function-pointer statics; 3 direct GDI entry points (ChoosePixelFormat /
SetPixelFormat / SwapBuffers) come from the import table itself instead
of GetProcAddress.  Listing 0x7d8e80..0x7d90c5 (exe, boundaries
verified: bare `ret` at 0x7d90c5 -- ZERO branches anywhere, a
straight-line call/store sequence).  VC6 shape per call:

    push <name literal>; push esi (hOpenGL); call edi  ; edi=[0x8472bc]
    ; the PREVIOUS eax lands in the callee's static between the pushes
    mov dword [<static>], eax

so the exe interleaves stores with calls; ours stores each result
immediately after its call -- identical (static, value) pairs, slightly
different store order, and both sides' stores go to side-specific image
addresses in any case.

Fixture: GetProcAddress stubbed BOTH sides -- exe kind 'iat' at its
kernel32 slot literal 0x8472bc (stdcall nargs 2 pop 8), ours kind
'code' at the win32_stubs shim body (('map', mangled), cdecl nargs 2
pop 0) -- same action both sides, returning a deterministic fake
pointer per name
(0x70000000 + crc32(name token) & 0x0FFFFFFF -- identical ASCII names
on both sides yield identical stored values, and the 0x7xxxxxxx range
collides with no emu region) and RECORDS [hModule token, 'cstr:' name]
so all 41 call records are kept and compared.  The 44 result statics
are compared through the image-globals byte-watch lane (CASE['image'],
c4242b0 shape): exe and ours store to side-specific image addresses, so
those writes leave the write-seq at EQUAL(state) and the byte-watch is
the honest verdict input.  The 3 GDI cells are byte-watched with a full
kept-divergence mask: the exe cell holds its own import table's slot
content (the raw file word in the emu; a loader-bound address at
runtime) while ours stores its compat shim address
(?ChoosePixelFormat@@YGHPAUHDC__@@PBUPIXELFORMATDESCRIPTOR@@@Z family,
gl_compat.obj) -- numerically divergent by construction, semantically
parallel "function to call" cells; the write-seq records the store on
both sides (COMPAT rule, deliberate deviation note).

The 2 sets drive two distinct module handles through the 41 records
(the HINSTANCE is only ever pushed, never dereferenced).  No
flip-proof set exists for this row: the exe function has zero
branches, so there is no control-flow-driving stub ret to flip -- the
41 compared call records plus the 44-cell byte watch are the proof.
"""

import struct
import zlib
from pathlib import Path

# (key, exe static VA, ours mangled static) -- ours resolved live from the
# build map; exe VAs frozen by the vanilla binary.
GL = [
    ('wglCreateContext', 0xa0e178,
     '?wglCreateContext@CChitin3d@@2P6GPAUHGLRC__@@PAUHDC__@@@ZA'),
    ('wglDeleteContext', 0xa0e180,
     '?wglDeleteContext@CChitin3d@@2P6GHPAUHGLRC__@@@ZA'),
    ('wglMakeCurrent', 0xa0e174,
     '?wglMakeCurrent@CChitin3d@@2P6GHPAUHDC__@@PAUHGLRC__@@@ZA'),
    ('wglGetCurrentDC', 0xa0e17c,
     '?wglGetCurrentDC@CChitin3d@@2P6GPAUHDC__@@XZA'),
    ('glBegin', 0x907524, '?glBegin@CVideo3d@@2P6GXI@ZA'),
    ('glBindTexture', 0x907528, '?glBindTexture@CVideo3d@@2P6GXII@ZA'),
    ('glBlendFunc', 0x907530, '?glBlendFunc@CVideo3d@@2P6GXII@ZA'),
    ('glClear', 0x90753c, '?glClear@CVideo3d@@2P6GXI@ZA'),
    ('glClearColor', 0x907544, '?glClearColor@CVideo3d@@2P6GXMMMM@ZA'),
    ('glClearDepth', 0x907548, '?glClearDepth@CVideo3d@@2P6GXN@ZA'),
    ('glColor4f', 0x9075a8, '?glColor4f@CVideo3d@@2P6GXMMMM@ZA'),
    ('glCullFace', 0x9075f8, '?glCullFace@CVideo3d@@2P6GXI@ZA'),
    ('glDeleteTextures', 0x907600, '?glDeleteTextures@CVideo3d@@2P6GXHPBI@ZA'),
    ('glDisable', 0x907610, '?glDisable@CVideo3d@@2P6GXI@ZA'),
    ('glEnable', 0x907634, '?glEnable@CVideo3d@@2P6GXI@ZA'),
    ('glEnd', 0x90763c, '?glEnd@CVideo3d@@2P6GXXZA'),
    ('glFlush', 0x90767c, '?glFlush@CVideo3d@@2P6GXXZA'),
    ('glFrontFace', 0x907690, '?glFrontFace@CVideo3d@@2P6GXI@ZA'),
    ('glGenTextures', 0x90769c, '?glGenTextures@CVideo3d@@2P6GXHPAI@ZA'),
    ('glGetError', 0x9076ac, '?glGetError@CVideo3d@@2P6GIXZA'),
    ('glGetIntegerv', 0x9076b4, '?glGetIntegerv@CVideo3d@@2P6GXIPAH@ZA'),
    ('glIsTexture', 0x907758, '?glIsTexture@CVideo3d@@2P6GEI@ZA'),
    ('glLineWidth', 0x907780, '?glLineWidth@CVideo3d@@2P6GXM@ZA'),
    ('glLoadIdentity', 0x907788, '?glLoadIdentity@CVideo3d@@2P6GXXZA'),
    ('glMatrixMode', 0x9077cc, '?glMatrixMode@CVideo3d@@2P6GXI@ZA'),
    ('glOrtho', 0x907808, '?glOrtho@CVideo3d@@2P6GXNNNNNN@ZA'),
    ('glPixelStorei', 0x907820, '?glPixelStorei@CVideo3d@@2P6GXIH@ZA'),
    ('glPointSize', 0x907830, '?glPointSize@CVideo3d@@2P6GXM@ZA'),
    ('glPolygonStipple', 0x90783c, '?glPolygonStipple@CVideo3d@@2P6GXPBE@ZA'),
    ('glPushMatrix', 0x90785c, '?glPushMatrix@CVideo3d@@2P6GXXZA'),
    ('glReadBuffer', 0x9078c4, '?glReadBuffer@CVideo3d@@2P6GXI@ZA'),
    ('glReadPixels', 0x9078c8, '?glReadPixels@CVideo3d@@2P6GXHHHHIIPAX@ZA'),
    ('glScissor', 0x907900, '?glScissor@CVideo3d@@2P6GXHHHH@ZA'),
    ('glShadeModel', 0x907908, '?glShadeModel@CVideo3d@@2P6GXI@ZA'),
    ('glTexCoord2f', 0x907940, '?glTexCoord2f@CVideo3d@@2P6GXMM@ZA'),
    ('glTexEnvf', 0x90799c, '?glTexEnvf@CVideo3d@@2P6GXIIM@ZA'),
    ('glTexImage2D', 0x9079c8, '?glTexImage2D@CVideo3d@@2P6GXIHHHHHIIPBX@ZA'),
    ('glTexParameterf', 0x9079cc, '?glTexParameterf@CVideo3d@@2P6GXIIM@ZA'),
    ('glTexSubImage2D', 0x9079e0,
     '?glTexSubImage2D@CVideo3d@@2P6GXIHHHHHIIPBX@ZA'),
    ('glVertex3f', 0x907a14, '?glVertex3f@CVideo3d@@2P6GXMMM@ZA'),
    ('glViewport', 0x907a50, '?glViewport@CVideo3d@@2P6GXHHHH@ZA'),
]

# (key, exe static VA, ours mangled static, ours compat fn) -- the 3 direct
# GDI pointers: exe stores its own IAT slot content, ours stores the compat
# shim address; the values diverge by construction (full kept-divergence
# mask in the image watch).
GDI = [
    ('gdi.ChoosePixelFormat', 0xa0e188,
     '?ChoosePixelFormat@CChitin3d@@2P6GHPAUHDC__@@PBUPIXELFORMATDESCRIPTOR@@@ZA',
     '?ChoosePixelFormat@@YGHPAUHDC__@@PBUPIXELFORMATDESCRIPTOR@@@Z'),
    ('gdi.SetPixelFormat', 0xa0e184,
     '?SetPixelFormat@CChitin3d@@2P6GHPAUHDC__@@HPBUPIXELFORMATDESCRIPTOR@@@ZA',
     '?SetPixelFormat@@YGHPAUHDC__@@HPBUPIXELFORMATDESCRIPTOR@@@Z'),
    ('gdi.SwapBuffers', 0xa0e170,
     '?SwapBuffers@CChitin3d@@2P6GHPAUHDC__@@@ZA',
     '?SwapBuffers@@YGHPAUHDC__@@@Z'),
]

GPA_EXE = 0x8472bc          # exe GetProcAddress IAT slot (frozen)


def _img():
    out = [{'name': k, 'orig': va, 'size': 4, 'ours': ('map', mangled)}
           for k, va, mangled in GL]
    out += [{'name': k, 'orig': va, 'size': 4, 'ours': ('map', mangled),
             'mask': [0, 1, 2, 3]}
            for k, va, mangled, _compat in GDI]
    return out


CASE = {
    'name': 'CChitin3d::InitOpenGL',
    'short': 'InitOpenGL',
    'exe': 0x7D8E80,
    'ours': ('map', '?InitOpenGL@@YAXPAUHINSTANCE__@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': _img(),
    'extra': {
        'gpa_ours': ('map',
                     '?GetProcAddress@@YAP6GHXZPAUHINSTANCE__@@PBD@Z'),
    },
}

SET_LIST = (
    ('std', {'handle': 0x00410000}),
    ('alt', {'handle': 0x12340000}),
)
SETS = dict(SET_LIST)


def _gpa(mach, raw):
    """Deterministic fake resolver: same name -> same pointer both sides."""
    name = mach._cstr_at(raw[1])
    return (0x70000000 + (zlib.crc32(name.encode('latin-1')) & 0x0FFFFFFF),
            [mach._norm(raw[0]), name])


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    hm = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, 0,
                [('hOpenGL', hm, 4, 'val')])
    m.set_arg('hOpenGL', 0, struct.pack('<I', inp['handle']))
    if side == 'orig':
        m.add_stub({'name': 'GetProcAddress', 'kind': 'iat',
                    'addr': GPA_EXE, 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'action': _gpa})
    else:
        # ours statically links the iwd2r_platform win32_stubs shim
        # ?GetProcAddress@@YAP6GHXZPAUHINSTANCE__@@PBD@Z (cdecl -- the
        # __imp__ kernel32 slot is never read from InitOpenGL), so the
        # ours-side hook is a code stub at the shim body.
        m.add_stub({'name': 'GetProcAddress', 'kind': 'code',
                    'addr': addrs['gpa_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': _gpa})
    return m
