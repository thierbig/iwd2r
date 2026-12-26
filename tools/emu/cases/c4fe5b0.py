"""CMessageEnterDialogMode::Run (exe 0x4FE5B0) - void thiscall(), a virtual: the
other machines follow the talker into a dialog.

  0x4FE618  the world screen is selected; this machine is not in control yet
  0x4FE653  the talker is asked for (GetShare) until neither shared nor denied:
            its gender picks the string table's variant (0x4FE693), a creature
            sets the dialog tokens (0x4FE6C9), and without a network or as the
            owner this machine gets control (0x4FE6F2)
  0x4FE740  a host notes who holds the dialog: the talker's owner, or nobody
  0x4FE784  time stops, the panels change (9 on with its first control off; the
            open one of 21_7 / 22_0 is remembered at +0x114C; four off, 21_0 on),
            the text display and the chat box move to panel 21_0
  0x4FEA40  the label 0x10000009 shows the party's gold
  0x4FEA4E  a creature's small portrait on control 11, which must exist
  0x4FEAE7  the whole view, its position (twice), cursor 0 and 4, no scrolling,
            mode 0x502 in control or 0x182 not, the area's name, an empty line
            of text, and the loaded dialog's flag

Kept differences: 0x4FE5FD, a client of a network game asking the server for the
dialog, is not in ours (a NOTE in the source, ADR 0002), so no set is a client
with a service provider.  When the talker is gone the exe goes on to use the
pointer GetShare never wrote (0x4FEA45); ours checks it, so no set is run without a
talker.
"""
import lib_model
import msg_model
from msg_model import DENIED, SHARED, SUCCESS, TYPE_DOOR, TYPE_SPRITE

VIEW = (0x10, 0x20, 0x330, 0x240)
CASE = msg_model.message(
    0x10, 'CMessageEnterDialogMode::Run', 'CMessageEnterDialogMode::Run', 0x4FE5B0,
    ('map', '?Run@CMessageEnterDialogMode@@UAEXXZ'),
    {**lib_model.extra('cstring', 'mem_ours'),
     **msg_model.extra(
         'getshare', 'releaseshare', 'assert', 'dialogtokens', 'stoptime', 'f695650', 'f695570',
         'getpanel', 'panel_active', 'panel_invalidate', 'getcontrol', 'panel_21_7', 'panel_22_0',
         'panel_21_0', 'panel_19_0', 'copydisplay', 'copychat', 'updatelabel', 'setenabled',
         'setportrait', 'setviewsize', 'getviewpos', 'setcursor', 'displaytext'),
     'view_orig': 0x8E7958, 'view_ours': ('map', '?stru_8E7958@CInfinity@@2VCRect@@A')})

SETS = {
    'owner': dict(host=1, owner=0x77),
    'host-of-other': dict(host=1, owner=0x51),
    'single-player': dict(host=1, owner=0x51, provider=0),
    'single-player-client': dict(host=0, owner=0x51, provider=0),
    'woman': dict(host=1, owner=0x77, gender=2),
    'gender-other': dict(host=1, owner=0x77, gender=3),
    'not-a-creature': dict(host=1, owner=0x77, kind=TYPE_DOOR),
    'first-panel-open': dict(host=1, owner=0x77, open=(0x70,)),
    'second-panel-open': dict(host=1, owner=0x77, open=(0x71,)),
    'both-open': dict(host=1, owner=0x77, open=(0x70, 0x71)),
    'no-portrait-control': dict(host=1, owner=0x77, portrait=False),
    'waits': dict(host=1, owner=0x77, rcs=[SHARED, DENIED, SHARED, SUCCESS]),
    'second-area': dict(host=1, owner=0x51, area=4),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    w.p32(this + 4, 0x1234)
    w.p32(this + 0xC, 0xBEEF)
    world, active, manager, cursor, sprite, area, ai = (
        w.block(n, s) for n, s in (('world', 0x1200), ('active engine', 0x20), ('manager', 0x40),
                                   ('cursor', 0x40), ('sprite', 0x7300), ('area', 0xB20),
                                   ('type', 0x40)))
    m.uc.mem_write(world + 0xE00, msg_model.pattern(0x400, 21))
    m.uc.mem_write(area + 0x1F0, b'AR4001\0\0')
    w.p32(area + 0x238, 5)
    for i, v in enumerate(VIEW):
        w.p32(addrs['view_' + side] + 4 * i, v)
    w.p32(w.chitin + 0x1C88, world)
    w.p32(w.chitin + 0x3C4, active)
    w.p32(w.chitin + 0x1C50, cursor)
    w.p32(w.game + 0x43E2, 0x33)
    w.p8(w.game + 0x37E0, inp.get('area', 0))
    w.p32(w.game + 0x37E2 + 4 * inp.get('area', 0), area)
    m.uc.mem_write(w.game + 0x1BB2, msg_model.pattern(0xB0, 9))
    w.session(host=inp['host'], provider=inp.get('provider', 3))
    # the string table's variant byte sits behind a member of another size
    variant = 0x1D04
    if side == 'ours':
        from pathlib import Path

        import layout
        variant = layout.nested_offset(Path(pe.path).with_suffix('.pdb'), 'CBaldurChitin',
                                       ('m_cTlkTable', 'field_58'))
    w.p8(w.chitin + variant, 0x7E)
    w.skip['chitin'] = (variant,)
    m.at_end.append(lambda: ['string variant', [w.read(w.chitin + variant, 1)]])
    w.vtable(world, {0xCC: ('GetManager', 0, manager, False)})
    w.vtable(active, {0x2C: ('SelectEngine', 1, 0)})
    w.p8(ai + 0x14, inp.get('gender', 1))
    w.vtable(sprite, {4: ('GetObjectType', 0, inp.get('kind', TYPE_SPRITE)),
                      0x10: ('GetAIType', 0, ai)})
    w.p32(sprite + 0x62, inp['owner'])
    m.uc.mem_write(sprite + 0x5D0, b'NAMES\0\0\0')

    ids = {'panel_21_7': 0x70, 'panel_22_0': 0x71, 'panel_21_0': 0x72, 'panel_19_0': 0x73}
    panels, controls = {}, {}
    for n in (9, *ids.values()):
        panels[n] = w.block(f'panel {n:#x}', 0x130)
        w.p32(panels[n] + 0xF4, int(n in inp.get('open', ())))
    old_panel, display = w.block('old panel', 0x10), w.block('old display', 0x40)
    w.p32(world + 0xEA8, display)
    w.p32(display + 6, old_panel)
    for p, n in ((9, 0), (0x72, 1), (0x72, 3), (0x72, 11)):
        controls[panels[p], n] = w.block(f'control {p:#x}.{n}', 0x40)
    if not inp.get('portrait', True):
        controls[panels[0x72], 11] = 0
    w.vtable(controls[panels[9], 0], {4: ('control SetActive', 1, 0)})
    w.stub('getpanel', lambda a: panels[a[1]], False)
    w.stub('getcontrol', lambda a: controls[a[0], a[1]], False)
    for key, value in ids.items():
        w.stub(key, value, False)

    views = iter((0x111, 0x222, 0x333, 0x444))

    def viewpos(a):
        w.p32(a[1], next(views))
        w.p32(a[2], next(views))
        return 0

    w.stub('getviewpos', viewpos, lambda a: [w.name(a[0])])
    # a member with variable arguments in the exe (`this` pushed first), a static in ours
    first = int(side == 'orig')
    w.stub('updatelabel', 0, lambda a: [w.name(a[first]), hex(a[first + 1]),
                                        lib.chars(a[first + 2]), a[first + 3]])
    w.stub('setportrait', 0, lambda a: [w.name(a[0]), w.read(a[1], 8)])
    w.stub('displaytext', 0, lambda a: [w.name(a[0]), lib.get(a[1]), lib.get(a[2]), hex(a[3]),
                                        hex(a[4]), hex(a[5]), a[6] & 0xFF])
    for key in ('dialogtokens', 'stoptime', 'f695650', 'f695570', 'panel_active',
                'panel_invalidate', 'copydisplay', 'copychat', 'setenabled', 'setviewsize',
                'setcursor'):
        w.stub(key)
    w.array({0x1234: (inp.get('rcs', [SUCCESS]), sprite)}, share=True)
    w.snapshot()
    return m
