"""0x7BD5A0 CVidMode::RenderFlash3d(rgb, rClip): the flash, a rectangle in one
colour (each byte / 255), without brightness or gamma."""
import gfx_model as gm

CASE = gm.case(0x7BD5A0, '?RenderFlash3d@CVidMode@@SAXIABVCRect@@@Z', 'CVidMode::RenderFlash3d', 'void', gl=True, convention='cdecl')
SETS = {f'{n}-b{b}-g{k}': dict(rgb=c, bright=b, gamma=k, clip=r)
        for n, c, r in (('white', 0xFFFFFF, (0, 0, 800, 600)), ('black', 0, (3, 5, 40, 41)), ('mixed', 0x4080C0, (-7, 9, 12, 3)),
                        ('other', 0x2F0110, (1, 2, 3, 4)))
        for b in (0, 40) for k in (0, 5)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, gl=True)
    g.brightness, g.gamma = inp['bright'], inp['gamma']
    return g.start([inp['rgb'], g.rect(inp['clip'])], conv='cdecl')
