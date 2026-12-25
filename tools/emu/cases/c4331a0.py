"""0x4331A0 CBaldurMessage::RequestClientSignal(BYTE signalToSend) -> BOOLEAN.

Asks the server to echo the signal backlog cursor (ours
src/CMessage.cpp:5284).  c436df0 (SendReformPartyAnnounceStatus) shape
with dwSize 2.  Listing 0x4331a0..0x4332a6 (exe, all boundaries
verified):

    SEH frame (scope 0x808e78)
    guards: session open [chitin+0x1032] AND hosting [+0x1033] --
      either false -> 0x433291 FALSE, no side effects.
    CreateBuffer inlined: cmp [0x8ABE0C],2 / jb operator_new(2)
      else esi = STATICBUFFER 0x8D8FE4; NULL -> bail FALSE (pool
      planted 2 every set -> static arm).
    buf[0] = [esp+0x18]  (signalToSend)
    buf[1] = byte [0x8E7528]  (CInfGame::byte_8E7528, mutable global)
    flags = [0x85E664] | [0x85E660]
    CString_Construct(&local, "" 0x8C5CF8)
    SSM(&name, flags, type [0x84CFB8]=83, subtype [0x84CFBA]=82,
        buf, 2), receiver chitin+0x952
    CString_Destruct(&local)
    esi != STATICBUFFER -> operator_delete (never, static arm)
    return TRUE (bails FALSE).

ours' source matches 1:1 (same guard pair via GetSessionOpen/
GetSessionHosting, CreateBuffer folds the static arm, same payload
order signalToSend then CInfGame::byte_8E7528, same SSM arg order
name/flags/type/subtype/buf/dwSize, DestroyBuffer static no-op,
return TRUE).  Ours reads its real ?byte_8E7528@CInfGame@@2EA global
-- planted per set both sides, so the payload lane is live data.

Comparison surface = call stream + wxbuf image lane + assert lanes:

* image watch 'wxbuf' (4 bytes of STATICBUFFER): exe 0x8D8FE4 vs ours
  ?STATICBUFFER@@3PAEA, zero-planted before the run on both sides
  (c4369e0 rule); the two payload bytes (signalToSend + the planted
  global) are the compared writes;
* [0x8ABE0C] pool free count planted 2 every set so the exe takes the
  static arm (ours folds); no operator_new/operator_delete stubs;
* SSM stub both sides (arg_masks: name temp + buffer ptr masked,
  receiver chitin+0x952 + flags + type + subtype + dwSize unmasked);
* type/subtype/flags exe image bytes/dwords asserted (83/82/0x100/
  0x200), ours folded constants asserted via its map statics;
* guards ours-side inline_ok stubs scripted from inp (exe inlines the
  reads over the planted chitin blob);
* 1 CString ctor + 1 dtor per side; ours' default-ctor header init
  inline_ok (c436df0 rule).

Control-flow flip: happy vs closed/not-host flips the gso/gsh stub
rets -- SSM+ctor+dtor records exist only in reaching sets (proven with
--verbose record counts).

Expected verdicts: reaching sets EQUAL(state) (payload bytes in the
watched lane), bail sets EQUAL -- empty stream, FALSE.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::RequestClientSignal',
    'short': 'ask server for signal backlog: 2-byte payload, all players',
    'exe': 0x4331A0,
    'ours': ('map', '?RequestClientSignal@CBaldurMessage@@QAEE E@Z'.replace(' ', '')),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 4}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm_orig': 0x7A84F0,   # exe CNetwork::SendSpecificMessage
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'ctorlp_orig': 0x7FCC88,    # exe CString_Construct
        'ctorlp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dtor_orig': 0x7FCC1A,      # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'pool_orig': 0x8ABE0C,      # CreateBuffer pool free count
        'cur_orig': 0x8E7528,       # exe CInfGame::byte_8E7528
        'cur_ours': ('map', '?byte_8E7528@CInfGame@@2EA'),
        'ty_orig': 0x84CFB8,        # MSG_TYPE_SIGNAL
        'ty_ours': ('map', '?MSG_TYPE_SIGNAL@CBaldurMessage@@2EB'),
        'st_orig': 0x84CFBA,        # MSG_SUBTYPE_SIGNAL_REQUEST
        'st_ours': ('map', '?MSG_SUBTYPE_SIGNAL_REQUEST@CBaldurMessage@@2EB'),
        'sal_orig': 0x85E660,       # SEND_ALL_PLAYERS
        'sal_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'sga_orig': 0x85E664,       # SEND_GUARANTEED
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    arg = blk_alloc(4)
    chit = blk_alloc(0x1100)  # covers chitin+0x1032/0x1033
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('a1', arg, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['sig']))

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x53'   # MSG_TYPE_SIGNAL
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x52'   # ..._REQUEST
        assert m.uc.mem_read(addrs['sal_orig'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)
    else:
        assert m.uc.mem_read(addrs['ty_ours'], 1) == b'\x53'
        assert m.uc.mem_read(addrs['st_ours'], 1) == b'\x52'
        assert m.uc.mem_read(addrs['sal_ours'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == 0x1032
        assert net_rel + net['m_bIsHost'][0] == 0x1033

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
        m.uc.mem_write(chit + 0x1033, struct.pack('<B', inp['host']))
        m.uc.mem_write(addrs['pool_orig'], struct.pack('<I', 2))
        m.uc.mem_write(addrs['cur_orig'], struct.pack('<B', inp['cur']))
        m.uc.mem_write(0x8D8FE4, b'\x00' * 4)
    else:
        m.uc.mem_write(addrs['cur_ours'], struct.pack('<B', inp['cur']))
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 4)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': a('ctorlp'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['host']},
                    'inline_ok': True})
    return m


SETS = {
    # reaching: guard passes, payload written, SSM fired, TRUE returned
    'happy':    dict(open=1, host=1, sig=0x42, cur=0x5A),
    # payload lanes: both bytes carry per-set inputs
    'sig-lo':   dict(open=1, host=1, sig=0x01, cur=0x5A),
    'cur-ff':   dict(open=1, host=1, sig=0x02, cur=0xFF),
    # bail arms: guard fails, no writes, no SSM, FALSE
    'closed':   dict(open=0, host=1, sig=0x42, cur=0x5A),
    'not-host': dict(open=1, host=0, sig=0x42, cur=0x5A),
}
