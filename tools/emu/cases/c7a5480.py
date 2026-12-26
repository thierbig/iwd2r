"""0x7A5480 CNetwork::FindModemAddress(address).

Not enumerated (+0x9F): -1.  Else the index of the first of the
m_nTotalModemAddresses (+0xA6) names at +0xAA that equals the address; the
compare is strcmp (0x7A54AD), so case counts.  -1 when none does.
"""
import struct

import lib_model
import member_fixture

CASE = {
    'name': 'CNetwork::FindModemAddress',
    'short': 'index of a modem name',
    'exe': 0x7A5480,
    'ours': ('map', '?FindModemAddress@CNetwork@@QAEHABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bModemEnumerated', 'm_nTotalModemAddresses', 'm_psModemAddress'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': lib_model.extra('cstring'),
}

NAMES = [b'Modem', b'Fast Modem', b'', b'Fast Modem', b'Last']
SETS = {
    'first': dict(find=b'Modem'),
    'first-of-two': dict(find=b'Fast Modem'),
    'last': dict(find=b'Last'),
    'empty-name': dict(find=b''),
    'case': dict(find=b'MODEM'),
    'prefix': dict(find=b'Mode'),
    'beyond-total': dict(find=b'Last', total=4),
    'none-listed': dict(find=b'Modem', total=0),
    'negative-total': dict(find=b'Modem', total=-1),
    'not-enumerated': dict(find=b'Modem', enumerated=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('address', blk_alloc(4), 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    off = ctx['off'][side]
    m.set_arg('address', 0, pack('<I', lib.new_chars(inp['find'])))
    m.set_this(off['m_bModemEnumerated'], bytes([inp.get('enumerated', 1)]))
    m.set_this(off['m_nTotalModemAddresses'], pack('<i', inp.get('total', len(NAMES))))
    m.set_this(off['m_psModemAddress'], pack('<5I', *[lib.new_chars(n) for n in NAMES]))
    return member_fixture.record_changes(m, CASE)
