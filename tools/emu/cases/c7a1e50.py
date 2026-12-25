"""0x7A1E50 CNetworkWindow::CNetworkWindow.

Both queue lists are constructed (block size 10, 0x7A1E76 and 0x7A1E8E), then
every member but the two buffer entries (+0xE to +0x2D) is zeroed.  The object
starts filled with 0xEE, so the bytes left alone are compared too.  The list
constructors run for real; only the vtable cells at +0x2E and +0x4A differ
between the images and are left out.
"""
import member_fixture

CASE = {
    'name': 'CNetworkWindow::CNetworkWindow',
    'short': 'lists constructed, members zeroed',
    'exe': 0x7A1E50,
    'ours': ('map', '??0CNetworkWindow@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': 0x88,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}

SETS = {'filled-ee': {'fill': 0xEE}, 'filled-01': {'fill': 1}}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, fill=inp['fill'])
    return member_fixture.record_changes(m, CASE, skip=((0x2E, 4), (0x4A, 4)))
