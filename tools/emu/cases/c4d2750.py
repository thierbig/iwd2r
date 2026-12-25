"""0x4D2750 CUIPanel::CUIPanel(CUIManager*, UI_PANELHEADER*).

Exe: the control list and the mosaic are constructed, m_rDirty is zeroed
(0x4D27A3); then the id, the origin twice (+0x24 and +0x2c), the size, all
doubled when the manager draws double size (+0xaa), and the flags from the
header; active and enabled are 1, everything else 0.  A header of type 1
(0x4D288F) gives the mosaic its resource: GetResObject(name, 0x3ec, TRUE) on
g_pChitin's cDimm, without requesting it, and the name only when that finds
something (0x4D2947); the mosaic's m_bDoubleSize follows the manager in both
cases (0x4D297F).

Fixture: the object starts as 0xEE bytes except the mosaic, whose constructor
(0x7B0AA0, its own case) is stubbed on both sides, so a member that one side
leaves alone shows up.  The CResRef functions run for real on both sides.
"""
import struct

CASE = {
    'name': 'CUIPanel::CUIPanel',
    'short': 'CUIPanel::CUIPanel',
    'exe': 0x4D2750,
    'ours': ('map', '??0CUIPanel@@QAE@PAVCUIManager@@PAUUI_PanelHeader_st@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': ('m_mosBackground',),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'mosaic_orig': 0x7B0AA0, 'mosaic_ours': ('map', '??0CVidMosaic@@QAE@XZ'),
        'res_orig': 0x786DF0,
        'res_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'empty_orig': 0x8474C4,
        'chitin_orig': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # ours' CResRef(char*) tail-zero calls CRT memset(ref+len, 0, 8-len)
        # through the vcruntime140 IAT (thunk 0xbe787f -> jmp [0x105aa28]);
        # unbound in the emu -> jump to garbage -> UC_ERR_READ_UNMAPPED.
        # Fires only when len < 8 (len == 8 skips the tail-zero), which is
        # why len-8 names pass and shorter names crash.
        'memsetiat_ours': ('import', 'memset'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, mgr, info = blk_alloc(0x12A), blk_alloc(0x100), blk_alloc(0x1C)
    cells = [blk_alloc(4), blk_alloc(4)]
    chitin, res = blk_alloc(0x800), blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x12A,
                [('manager', cells[0], 4, 'val'), ('panelInfo', cells[1], 4, 'val')])
    uc = m.uc
    mosaic = ctx['off'][side]['m_mosBackground']
    start = bytearray(b'\xEE' * 0x12A)
    start[mosaic:mosaic + 0xB4] = bytes(0xB4)
    uc.mem_write(this, bytes(start))
    m.this_init = bytes(start)
    double, dimm = 0xAA, 0x542
    if side == 'ours':
        import layout
        double = layout.our_offsets(ctx['pdb'], 'CUIManager')['m_bDoubleSize'][0]
        dimm = layout.our_offsets(ctx['pdb'], 'CChitin')['cDimm'][0]
    uc.mem_write(cells[0], struct.pack('<I', mgr))
    uc.mem_write(cells[1], struct.pack('<I', info))
    uc.mem_write(mgr + double, struct.pack('<I', inp['double']))
    uc.mem_write(info, struct.pack('<I6H8sHH', inp['id'], *inp['rect'], inp['type'], 0xDDDD,
                                   inp['mosaic'], 0xCCCC, inp['flags']))
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    def getres(mach, a):
        name = bytes(uc.mem_read(a[1], 8))
        return (res if inp['found'] else 0), [a[0] - chitin - dimm, name, a[2] & 0xFFFF, a[3]]

    def set_empty(mach, a):
        # ours has this inline
        uc.mem_write(a[0], bytes(16))
        for i in range(4):
            mach._rec_write(a[0] + 4 * i, 4, 0)
        return 1, None

    m.add_stub({'name': 'CVidMosaic::CVidMosaic', 'kind': 'code',
                'addr': addrs['mosaic_' + side], 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'ret': 'ecx'})
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code', 'addr': addrs['res_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12, 'action': getres})
    if side == 'orig':
        m.add_stub({'name': 'SetRectEmpty', 'kind': 'iat', 'addr': addrs['empty_orig'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4, 'action': set_empty})
    else:
        # ours' CRT memset via the vcruntime140 IAT; exe inlines the
        # zero-fill, so one-sided inline_ok absorbs the call asymmetry
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memsetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill', 'inline_ok': True})
    return m


SETS = {k: dict(dict(id=7, rect=(10, 20, 300, 200), type=0, mosaic=b'GUIINV\0\0', flags=0,
                     double=0, found=1), **v) for k, v in {
    'plain': dict(),
    'double': dict(double=1),
    'unsigned': dict(rect=(0xFFFF, 0x8000, 0xFFFE, 0x8001)),
    'unsigned-double': dict(rect=(0xFFFF, 0x8000, 0xFFFE, 0x8001), double=1),
    'flags': dict(flags=0xA5A5, id=0xFFFFFFFE),
    'mosaic': dict(type=1),
    'mosaic-lower-case': dict(type=1, mosaic=b'stonebig'),
    'mosaic-double': dict(type=1, double=1),
    'mosaic-missing': dict(type=1, found=0, double=1),
    'mosaic-unnamed': dict(type=1, mosaic=bytes(8), double=1),
    'type-2': dict(type=2),
}.items()}
