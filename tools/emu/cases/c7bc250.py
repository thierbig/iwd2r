"""0x7BC250 CVidMode::DrawLine3d(from, to, rSurface, colour): the clipped line,
drawn left to right or top to bottom and one pixel longer when it is straight."""
import gfx_model as gm

CASE = gm.case(0x7BC250, '?DrawLine3d@CVidMode@@QAEHHHHHABVCRect@@I@Z', 'CVidMode::DrawLine3d', 'u32', gl=True)
R = (0, 0, 60, 50)
SETS = {f'{a}-{b}-{i}'.replace(' ', ''): dict(a=a, b=b, r=r, rgb=c)
        for a in ((10, 10), (30, 5), (-9, 20)) for b in ((10, 10), (10, 30), (40, 10), (45, 47), (2, 3), (90, -20), (30, 5))
        for i, (r, c) in enumerate(((R, 0x4080C0), ((12, 8, 28, 26), 0xFF00FF)))}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, gl=True)
    return g.start([*inp['a'], *inp['b'], g.rect(inp['r']), inp['rgb']], this=gm.MODE)
