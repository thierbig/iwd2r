"""0x795C50 CVidMode::DestroySurface(ppSurface): release the surface and clear
the pointer; NULL at either level does nothing."""
import gfx_model as gm

CASE = gm.case(0x795C50, '?DestroySurface@CVidMode@@UAEXPAPAVIDirectDrawSurface@@@Z',
               'CVidMode::DestroySurface', 'void')
SETS = {'surface': dict(p=1, s=1), 'no-surface': dict(p=1, s=0), 'null': dict(p=0, s=0)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx)
    cell = g.blob((gm.SURF_OBJ if inp['s'] else 0).to_bytes(4, 'little'))
    return g.start([cell if inp['p'] else 0], this=gm.MODE)
