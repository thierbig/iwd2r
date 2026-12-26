"""0x433BE0 CBaldurMessage::SendProgressBarStatus(LONG, LONG, BOOLEAN,
LONG, BOOLEAN, DWORD) -> BOOLEAN.

Builds the 18-byte PROGRESSBAR_STATUS payload and broadcasts it
(ours src/CMessage.cpp:5687).  Guards the session-open byte, fills
pData[0..0x11] = { progress, target, bWaiting(byte), waitingReason,
bTimeoutVisible(byte), secondsToTimeout }, then SendSpecificMessage("",
SEND_GUARANTEED|SEND_ALL_PLAYERS, MSG_TYPE_PROGRESSBAR,
MSG_SUBTYPE_PROGRESSBAR_STATUS, pData, 18), destroys the buffer, TRUE.
Listing 0x433be0..0x433d27 (exe, verified):

    empty-CString temp from [0x8c1758] -> [esp+4]
    al = [g_pChitin+0x1032]; test -> closed arm: dtor 0x7fcc1a,
      xor al,al, ret 0x18
    CreateBuffer inline: pool [0x8abe0c] >= 0x12 -> static 0x8d8fe4,
      else operator new(18) 0x7fc95b; NULL -> bail FALSE
    payload stores: [esi]=arg1, [esi+4]=arg2, [esi+8]=byte arg3,
      [esi+9]=arg4, [esi+0xd]=byte arg5, [esi+0xe]=arg6
    edi = [0x85e660]|[0x85e664] = SEND_ALL_PLAYERS|SEND_GUARANTEED
    CString operator=(LPCTSTR) 0x7fcd57 <- literal 0x8c5cf8 ("")
    edx = byte [0x84ced5] SUBTYPE; eax = byte [0x84ced4] TYPE
    thiscall 0x7a84f0 on [g_pChitin+0x952]:
      (CString&, flags, type, subtype, pData, dwSize=0x12)
    DestroyBuffer inline: esi == 0x8d8fe4 -> skip, else operator delete
    mov al,1; ret 0x18.  `this` unused on both sides.

Fixture = c4333c0 clone (row 4): exe pool gate planted 0x12 (>= the
18-byte request -> static arm, no new/delete stubs); ours folds its
CreateBuffer to the static arm for every len <= 0x4000 (src/CMessage.cpp:57
-- absorbed asymmetry, buffer identity compared through the watched
STATICBUFFER lane, zero-planted both sides).  CString(""): exe assigns
from the "" literal (operator=(LPCTSTR) stub, inline_ok); ours default-
ctor + operator= -- absorbed inline_ok asymmetry (c4333c0 rule).
SendSpecificMessage stub compares the CString& slot (masked), flags,
type, subtype, pData and dwSize lanes unmasked.

Constants asserted from real image bytes both sides: TYPE 0x1E (30)
[0x84CED4], SUBTYPE 0 (0x84CED5), SEND_ALL_PLAYERS 0x100 (0x85E660),
SEND_GUARANTEED 0x200 (0x85E664); ours via map statics.

Sets: two full-broadcast sets over byte/dword arg extremes (payload
lane is the watched STATICBUFFER, so byte args at 0xFF/0x80 prove the
byte-width stores), the closed-session bail, and the zero-values set.
Expected verdicts: reaching sets EQUAL(state) (payload lands in the
zero-planted STATICBUFFER lane), bail EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::SendProgressBarStatus',
    'short': 'broadcast 18-byte progressbar status, GUARANTEED|ALL',
    'exe': 0x433BE0,
    'ours': ('map', '?SendProgressBarStatus@CBaldurMessage@@QAEEHHEHEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x20,           # `this` unused on both sides
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x12}],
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
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'pool_orig': 0x8ABE0C,      # CreateBuffer pool free count
        'ty_orig': 0x84CED4,        # MSG_TYPE_PROGRESSBAR
        'ty_ours': ('map', '?MSG_TYPE_PROGRESSBAR@CBaldurMessage@@2EB'),
        'st_orig': 0x84CED5,        # MSG_SUBTYPE_PROGRESSBAR_STATUS
        'st_ours': ('map',
                    '?MSG_SUBTYPE_PROGRESSBAR_STATUS@CBaldurMessage@@2EB'),
        'sal_orig': 0x85E660,       # SEND_ALL_PLAYERS
        'sal_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'sga_orig': 0x85E664,       # SEND_GUARANTEED
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chit = blk_alloc(0x1200)   # covers the +0x1032 session-open guard
    args = [blk_alloc(4) for _ in range(6)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [(f'a{i}', args[i - 1], 4, 'val') for i in range(1, 7)])
    for i, key in enumerate(['progress', 'target', 'waiting',
                             'reason', 'visible', 'seconds']):
        m.set_arg(f'a{i + 1}', 0, pack('<I', inp[key] & 0xFFFFFFFF))

    # -- image constants (asserted, never planted) ------------------------
    for k, want in (('ty', 0x42), ('st', 0x53)):
        got = m.uc.mem_read(a(k), 1)[0]
        assert got == want, f'{k}: {got:#x} != {want:#x}'
    for k, want in (('sal', 0x100), ('sga', 0x200)):
        got = struct.unpack('<I', m.uc.mem_read(a(k), 4))[0]
        assert got == want, f'{k}: {got:#x} != {want:#x}'
    if side == 'ours':
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        assert net_rel + layout.our_offsets(
            pdb, 'CNetwork')['m_bConnectionEstablished'][0] == 0x1032

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, pack('<B', inp['open']))
    if side == 'orig':
        # pool >= 18 requested bytes -> exe static arm (no new/delete)
        m.uc.mem_write(addrs['pool_orig'], pack('<I', 0x12))
        m.uc.mem_write(0x8D8FE4, b'\x00' * 0x12)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 0x12)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # idx5 = pData: each side passes its own STATICBUFFER
                # (orig 0x8D8FE4 vs ours ('map','?STATICBUFFER@@3PAEA'));
                # buffer identity is proven by the wxbuf image lane.
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    # inline_ok both sides: the exe default-ctors the CString temp before
    # the session guard (inlined shared-empty copy at 0x433bfc), so its
    # dtor 0x7FCC1A also fires on the closed path; ours builds the temp at
    # the SendSpecificMessage call site and the optimizer elides the
    # side-effect-free ctor/dtor pair from that arm. Empty-string
    # ctor/dtor has no observable effect either way.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    # CString(""): exe assigns from the literal; ours default-ctor + =
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('oplit'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
    return m


SETS = {
    # byte args at extremes (bWaiting=0xFF, visible=0x80): byte-width
    # stores visible in the STATICBUFFER lane
    'extremes': dict(progress=0x12345678, target=0x76543210, waiting=0xFF,
                     reason=0x0A0B0C0D, visible=0x80, seconds=600, open=1),
    # zero values: every lane 0 still stores (payload all-zero vs plant)
    'zeros': dict(progress=0, target=0, waiting=0, reason=0, visible=0,
                  seconds=0, open=1),
    # closed-session bail: FALSE, no buffer, no SSM
    'closed': dict(progress=1, target=1, waiting=1, reason=1, visible=1,
                   seconds=1, open=0),
    # negative LONG lanes (progress/reason as negative dwords)
    'negatives': dict(progress=0xFFFFFFFB, target=0x00000005, waiting=1,
                      reason=0x80000000, visible=1, seconds=9999, open=1),
    # boundary seconds + mid flags
    'mid': dict(progress=50, target=100, waiting=1, reason=3, visible=1,
                seconds=30, open=1),
}
