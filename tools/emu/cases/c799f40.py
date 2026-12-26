"""CVidMode::CheckResults (exe 0x799F40) - thiscall(HRESULT), ret 4, BOOL

TRUE for 0; a lost surface (0x887601C2) restores the surfaces (virtual, 0x799F51)
and returns FALSE; any other result is FALSE.
"""
import struct

CASE = {
    'name': 'CVidMode::CheckResults', 'short': 'CVidMode::CheckResults',
    'exe': 0x799F40, 'ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xD0, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {'vt_ours': ('map', '??_7CVidMode@@6B@'),
              'restore_ours': ('map', '?RestoreSurfaces@CVidMode@@UAEXXZ')},
}


def _target(m, at):
    """Where a vtable slot leads, through an incremental-link jump."""
    to = struct.unpack('<I', m.uc.mem_read(at, 4))[0]
    code = bytes(m.uc.mem_read(to, 5))
    return (to + 5 + struct.unpack('<i', code[1:])[0]) if code[0] == 0xE9 else to


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, hr, vt = blk_alloc(0xD0), blk_alloc(4), blk_alloc(0x140)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD0, [('hr', hr, 4, 'val')])
    m.uc.mem_write(hr, struct.pack('<I', inp['hr']))
    m.uc.mem_write(this, struct.pack('<I', vt))
    # every slot answers with its own number; RestoreSurfaces is 0x100 in the
    # exe's table and has our class's slot in ours
    slot = 0x100
    if side == 'ours':
        table, want = addrs['vt_ours'], addrs['restore_ours']
        slot = next(i for i in range(0, 0x140, 4) if _target(m, table + i) == want)
    for i in range(0, 0x140, 4):
        at = STUB_PAGE + 0x800 + 4 * i
        m.uc.mem_write(vt + i, struct.pack('<I', at))
        m.add_stub({'name': 'RestoreSurfaces' if i == slot else f'slot {i:#x}', 'kind': 'code',
                    'addr': at, 'conv': 'thiscall', 'nargs': 0, 'pop': 0})
    return m


SETS = {'ok': dict(hr=0), 'lost': dict(hr=0x887601C2), 'busy': dict(hr=0x8876021C),
        'false-1': dict(hr=1), 'fail': dict(hr=0x80004005), 'near': dict(hr=0x887601C3)}
