"""0x7BC200 CVidMode::GetTextureId(): drops the textures waiting for deletion,
then takes one new name from OpenGL.  DeleteDisposableTextures has its own
case; here only the order and the returned name matter."""
import gfx_model as gm

STUBS = {'DeleteDisposable': (0x7BEDE0, '?DeleteDisposableTextures@CVidMode@@QAEXXZ', 'thiscall', 0),
         'CheckResults3d': (0x7BEA80, '?CheckResults3d@CVidMode@@QAEHH@Z', 'thiscall', 1)}
CASE = gm.case(0x7BC200, '?GetTextureId@CVidMode@@UAEIXZ', 'CVidMode::GetTextureId', 'u32',
               STUBS, gl=True)
SETS = {'one': dict(id=1), 'big': dict(id=0x1234567)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, stubs=STUBS, gl=True)
    m = g.start(this=gm.MODE)
    gen = g._glfn('glGenTextures', 'ip')

    def fn(n, p):
        g.write(p, 'I', inp['id'])
        return gen(n, p)
    g.write(g.a('gl_glGenTextures'), 'I', g._model('glGenTextures', 'stdcall', 2, fn))
    return m
