"""0x4333C0 CBaldurMessage::SendSignal(BYTE signalType, BYTE signalToSend) -> BOOLEAN.

Queue-side signal send (ours src/CMessage.cpp:5374, tail fixed to
`return TRUE` in 0788f2c0b per exe 0x433519).  Listing
0x4333c0..0x433526 (exe, all boundaries verified):

    SEH frame; sSendTo header-initialized in-frame from [0x8C1758]
    guard: session open [chitin+0x1032] -> else destruct+bail FALSE
      (0x433409 xor al,al)
    CreateBuffer inlined: cmp [0x8ABE0C],2 / jb operator_new(2) else
      esi = STATICBUFFER 0x8D8FE4; NULL -> bail FALSE (0x43344e)
    buf[0] = [esp+0x18] signalType;  buf[1] = [esp+0x1c] signalToSend
    cmp al, [0x84CFBC] SIGNAL_SERVER(83); jne 0x4334b2 else-branch
    SERVER: edi = [0x85E664] (GUARANTEED); host id = [chitin+0x10E0];
      id == -1 -> CString_operator_equ(lit "" 0x8C5CF8) 0x7FCD57
      else     -> CString_operator_equ(char* [chitin+id*4+0x1088])
                  0x7FCD07            (GetHostPlayerName inlined)
    else:   operator_equ(lit "" 0x7FCD57); edi |= [0x85E660]
    SSM(&sSendTo, flags, type [0x84CFB8]=83, subtype [0x84CFB9]=83,
        buf, 2), receiver chitin+0x952
    free unless static; destruct sSendTo; mov al,1 (0x433519); ret 8.

ours matches modulo one structural asymmetry: ours calls
CNetwork::GetHostPlayerName(CString&) as a real function where the exe
inlined it into the two operator= variants, and ours builds sSendTo
with its default ctor where the exe header-initializes in-frame.
Those name-construction stubs are inline_ok on both sides (records
absorbed, Task 216 rule); the branch choice is still compared through
the UNMASKED SSM flags lane (SERVER -> 0x200, else -> 0x300).

Comparison surface = call stream (SSM + dtor) + wxbuf image lane
(payload bytes) + guard flip:

* image watch 'wxbuf' (4 bytes of STATICBUFFER, zero-planted): the two
  payload bytes (signalType, signalToSend) are the compared writes;
* SSM stub both sides arg_masks [None,0,None,None,None,0,None]:
  receiver chitin+0x952, flags, type, subtype, dwSize compared; name
  CString& and buffer ptr masked;
* CString dtor stub compared both sides (fires in bail arms too);
* [0x8ABE0C] planted 2 every set (exe static arm; ours folds);
* host id [chitin+0x10E0] planted per set (-1 vs 0) to drive both exe
  operator= variants; [chitin+0x1088] planted as a name-block pointer.

Expected verdicts: reaching sets EQUAL(state) (payload bytes in the
watched lane), bail EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::SendSignal',
    'short': 'send a signal: SERVER->host name+GUARANTEED, else all players',
    'exe': 0x4333C0,
    'ours': ('map', '?SendSignal@CBaldurMessage@@QAEEEE@Z'),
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
        'dtor_orig': 0x7FCC1A,      # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'oplit_orig': 0x7FCD57,     # exe CString operator=(LPCTSTR)
        'oplit_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'opptr_orig': 0x7FCD07,     # exe CString operator=(char*), inlined gphn
        'opptr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'gphn_ours': ('map', '?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'pool_orig': 0x8ABE0C,      # CreateBuffer pool free count
        'ty_orig': 0x84CFB8,        # MSG_TYPE_SIGNAL
        'ty_ours': ('map', '?MSG_TYPE_SIGNAL@CBaldurMessage@@2EB'),
        'st_orig': 0x84CFB9,        # MSG_SUBTYPE_SIGNAL
        'st_ours': ('map', '?MSG_SUBTYPE_SIGNAL@CBaldurMessage@@2EB'),
        'ssv_orig': 0x84CFBC,       # SIGNAL_SERVER
        'ssv_ours': ('map', '?SIGNAL_SERVER@CBaldurMessage@@2EB'),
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
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    chit = blk_alloc(0x1200)  # covers +0x1032 guard, +0x10E0 host id, +0x1088
    name = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('a1', a1, 4, 'val'), ('a2', a2, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['sig']))
    m.set_arg('a2', 0, struct.pack('<I', inp['data']))

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x53'   # 83
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x53'   # 83
        assert m.uc.mem_read(addrs['ssv_orig'], 1) == b'\x53'  # 83
        assert m.uc.mem_read(addrs['sal_orig'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)
    else:
        assert m.uc.mem_read(addrs['ty_ours'], 1) == b'\x53'
        assert m.uc.mem_read(addrs['st_ours'], 1) == b'\x53'
        assert m.uc.mem_read(addrs['ssv_ours'], 1) == b'\x53'
        assert m.uc.mem_read(addrs['sal_ours'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == 0x1032

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    if side == 'orig':
        m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
        m.uc.mem_write(chit + 0x10E0, struct.pack('<i', inp['hid']))
        m.uc.mem_write(chit + 0x1088, struct.pack('<I', name))
        m.uc.mem_write(addrs['pool_orig'], struct.pack('<I', 2))
        m.uc.mem_write(0x8D8FE4, b'\x00' * 4)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 4)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    # name construction: absorbed asymmetry (exe inlines gphn into two
    # operator= variants; ours calls gphn and builds via default ctor).
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('oplit'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(char*)', 'kind': 'code',
                'addr': addrs['opptr_orig'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetHostPlayerName', 'kind': 'code',
                    'addr': addrs['gphn_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
    return m


SETS = {
    # SERVER branch, host id 0 -> exe operator=(char*) variant
    'server-host':  dict(open=1, sig=83, data=0x2A, hid=0),
    # SERVER branch, host id -1 -> exe operator=("") variant
    'server-noid':  dict(open=1, sig=83, data=0x2A, hid=-1),
    # else branch: flags lane flips to GUARANTEED|ALL_PLAYERS (0x300)
    'allplayers':   dict(open=1, sig=52, data=0x2A, hid=-1),
    'allplayers-2': dict(open=1, sig=0, data=0xFF, hid=0),
    # guard bail: no writes, no SSM, FALSE
    'closed':       dict(open=0, sig=83, data=0x2A, hid=-1),
}
