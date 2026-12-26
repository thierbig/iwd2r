"""0x7A54E0 CNetwork::GetModemAddress(n, address&).

Enumerated (+0x9F) and 0 <= n < m_nTotalModemAddresses (+0xA6, signed): the name
at +0xAA + 4n is assigned to the caller's string, TRUE.  Else FALSE and the
string is left alone.
"""
import struct

import lib_model
import member_fixture

CASE = {
    'name': 'CNetwork::GetModemAddress',
    'short': 'modem name by index',
    'exe': 0x7A54E0,
    'ours': ('map', '?GetModemAddress@CNetwork@@QAEEHAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bModemEnumerated', 'm_nTotalModemAddresses', 'm_psModemAddress'),
    'field_mapped': False,
    'returns': 'u8',
    'extra': lib_model.extra('cstring'),
}

NAMES = [b'Modem', b'Fast Modem', b'Last']
SETS = {
    'first': dict(n=0),
    'last': dict(n=2),
    'past-end': dict(n=3),
    'negative': dict(n=-1),
    'beyond-total': dict(n=2, total=2),
    'none-listed': dict(n=0, total=0),
    'not-enumerated': dict(n=0, enumerated=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    BLK_PTR[0] = BLK_LO
    this, out = blk_alloc(CASE['this_size']), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('n', blk_alloc(4), 4, 'val'), ('address', out, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    off = ctx['off'][side]
    m.set_arg('n', 0, pack('<i', inp['n']))
    m.set_arg('address', 0, pack('<I', lib.new_chars(b'before')))
    m.set_this(off['m_bModemEnumerated'], bytes([inp.get('enumerated', 1)]))
    m.set_this(off['m_nTotalModemAddresses'], pack('<i', inp.get('total', len(NAMES))))
    m.set_this(off['m_psModemAddress'], pack('<3I', *[lib.new_chars(n) for n in NAMES]))
    m.at_end.append(lambda: ['address', [lib.get(out)]])
    return member_fixture.record_changes(m, CASE)
