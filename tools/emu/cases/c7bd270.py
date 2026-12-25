"""0x7BD270 CVidMode::RenderTint3d(rgbTint, rClip): the light of an area over the
whole view, through the brightness (its bytes inverted) and gamma settings."""
import gfx_model as gm

CASE = gm.case(0x7BD270, '?RenderTint3d@CVidMode@@SAXIABVCRect@@@Z', 'CVidMode::RenderTint3d', 'void', gl=True, convention='cdecl')
SETS = {f'{n}-b{b}-g{k}': dict(rgb=c, bright=b, gamma=k, clip=r)
        for n, c, r in (('white', 0xFFFFFF, (0, 0, 800, 600)), ('black', 0, (3, 5, 40, 41)), ('mixed', 0x4080C0, (-7, 9, 12, 3)),
                        ('other', 0x2F0110, (1, 2, 3, 4)))
        for b in (0, 1, 40, 255) for k in (0, 1, 5, 200)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, gl=True)
    g.brightness, g.gamma = inp['bright'], inp['gamma']
    return g.start([inp['rgb'], g.rect(inp['clip'])], conv='cdecl')
