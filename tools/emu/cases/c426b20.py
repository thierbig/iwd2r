"""0x426B20 CBaldurChitin::DetectBaldurCD -- CD-check bypass: the exe
function is a two-instruction stub, `mov al,1 / ret` (0x426b20..0x426b22)
-- the drive-enumeration body once at this address was patched away (the
recovered source notes it looks like a GOG no-CD hack; the SEH
GetLogicalDrives/GetDriveType loop visible after the `ret` belongs to the
next function in the linear sweep, not to this row).  Ours
(src/CBaldurChitin.cpp:2391) is the same one-liner: `return TRUE`.

Zero-stub case -- no callees, no reads, no writes.  The whole observable
behavior is the EAX=1 return over an untouched engine region.
"""

CASE = {
    'name': 'CBaldurChitin::DetectBaldurCD',
    'short': 'BaldurChitin::DetectBaldurCD',
    'exe': 0x426B20,
    # QAEEX: non-virtual BOOLEAN-returning in ours' build (map-checked)
    'ours': ('map', '?DetectBaldurCD@CBaldurChitin@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x100, [])


SETS = {
    # single set: both sides must return 1 over an untouched region
    'always-true': dict(),
}
