"""0x7A46E0 CNetwork::AddServiceProviderToList(name, guid, connection, size).

At index n = m_nTotalServiceProviders (+0x20): an old connection block (+0x24)
is freed, a new one of `size` bytes is filled from `connection`, the GUID goes
to +0x4C + 16n and the name to +0x38 + 4n, and n goes up by one.

0x7A4705 tests the address of the array, never NULL, where the source meant the
new block; ours tests the block.  operator new does not give NULL here.
"""
import struct

import lib_model
import member_fixture

CASE = {
    'name': 'CNetwork::AddServiceProviderToList',
    'short': 'one more service provider',
    'exe': 0x7A46E0,
    'ours': ('map', '?AddServiceProviderToList@CNetwork@@QAEXABVCString@@ABUGUID@@PAXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nTotalServiceProviders', 'm_pServiceProviderConnections',
                'm_serviceProviderNames'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {**lib_model.extra('cstring', 'mem_ours'),
              'new_orig': 0x7FC95B, 'new_ours': ('map', '??2@YAPAXI@Z'),
              'delete_orig': 0x7FC984, 'delete_ours': ('map', '??3@YAXPAX@Z')},
}

SETS = {
    'first': dict(n=0, size=8),
    'last-slot': dict(n=4, size=13),
    'replaces': dict(n=2, size=16, old=True),
    'no-data': dict(n=1, size=0),
    'three-bytes': dict(n=1, size=3, name=b''),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    args = [('name', blk_alloc(4), 4, 'ref'), ('guid', blk_alloc(16), 16, 'ref'),
            ('connection', blk_alloc(16), 16, 'ref'), ('size', blk_alloc(4), 4, 'val')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], args)
    lib = lib_model.Lib(m, side, addrs)
    m.add_stub({'name': 'new', 'kind': 'code', 'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': lib.m_new})
    m.add_stub({'name': 'delete', 'kind': 'code', 'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': lib.m_delete})
    m.set_this(0, b'\xEE' * CASE['this_size'])
    m.set_arg('name', 0, pack('<I', lib.new_chars(inp.get('name', b'TCP/IP'))))
    m.set_arg('guid', 0, bytes(range(0x40, 0x50)))
    m.set_arg('connection', 0, bytes(range(0x81, 0x91)))
    m.set_arg('size', 0, pack('<I', inp['size']))
    off, n = ctx['off'][side], inp['n']
    old = lib.big_block(0x20)
    lib.blocks[old] = 'old block'
    m.set_this(off['m_nTotalServiceProviders'], pack('<I', n))
    m.set_this(off['m_pServiceProviderConnections'], pack('<5I', *[
        old if inp.get('old') and i == n else 0 for i in range(5)]))
    names = off['m_serviceProviderNames']
    m.set_this(names, pack('<5I', *[lib.empty] * 5))
    m.at_end.append(lambda: ['name', [lib.get(this + names + 4 * n)]])
    # The name's cell holds a string pointer; `name` above compares its text.
    return member_fixture.record_changes(m, CASE, skip=((names, 20),))
