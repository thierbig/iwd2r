"""0x434300 CBaldurMessage::OnDialogReplyFromServer(BYTE*, DWORD)
-> BOOLEAN.

Client-side handler for the guaranteed DIALOG permit reply (ours
src/CMessage.cpp:5977).  Bails FALSE when the session is closed OR we
are the host (only a client waits for the host's answer); otherwise
loads bValue = pMessage[SPEC_MSG_HEADER_LENGTH] and stores the reply
triplet into the CBaldurMessage: m_bDialogReplyValue = bValue,
m_bDialogReplyReturned = TRUE, m_nDialogReplyUpdates = 5, returning
bValue.  `dwSize` is unread on both sides.
Listing 0x434300..0x434348 (exe, verified; 21 instrs incl. the
0x434345..0x434348 bail tail):

    dl = [g_pChitin 0x8cf6d8 + 0x1032]; test -> bail (session closed)
    bl = [.. + 0x1033]; dl = 1; cmp bl, dl -> bail (hosting == TRUE)
    eax = [esp+4] (pByteMessage); esi = [0x85e670]
      (SPEC_MSG_HEADER_LENGTH == 3, asserted from image bytes)
    al = [esi + eax]                   # pMessage[3]
    [ecx + 0xd5] = al                  # m_bDialogReplyValue /* 00D5 */
    [ecx + 0xd4] = dl (=1)             # m_bDialogReplyReturned /* 00D4 */
    dword [ecx + 0xd6] = 5             # m_nDialogReplyUpdates /* 00D6 */
    pop esi; ret 8
    bail: xor al, al; ret 8            # no CString temp, no dtor

Fixture = c433be0-clone guards (exe inlines the session getters as
[g_pChitin+0x1032]/[+0x1033] byte loads; ours' out-of-line
GetSessionOpen/GetSessionHosting are inline_ok stubs retting the
pre-planted bytes).  `this` IS the comparison surface: the three
member stores land in the this-lane (exe facts 0xd4/0xd5/0xd6 asserted
against our layout via layout.our_offsets -- never pinned on the ours
side); the this-lane is pre-planted 0xAA/0xBB/0xCCCCCCCC so the
TRUE/5 stores are visible even where they overwrite 0.  SPEC_MSG
_HEADER_LENGTH is read as a dword global on the exe side, so it is
asserted (=3) rather than planted, and matched on ours via map
static.  The reply byte lives in a plain block-area arg block; no
buffer lanes (the function writes no STATICBUFFER pool byte).

Sets: reply byte 0 (stores visible over the pre-plant, ret 0), reply
byte 1 (ret 1), hosting=2 edge (exe `cmp 1` and ours `== TRUE` both
proceed on non-1 hosting), the GetSessionOpen ret 1->0 FLIP (closed
session: bail arm, no member stores, no calls past the first guard --
proven with --verbose), and the hosting==TRUE bail (second guard arm,
first guard taken: ours' short-circuit drops the GetSessionHosting
call).

Expected verdicts: reaching sets EQUAL(state) (this-lane stores), both
bail arms EQUAL (write-free on both sides).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnDialogReplyFromServer',
    'short': 'client stores the DIALOG permit reply triplet',
    'exe': 0x434300,
    'ours': ('map', '?OnDialogReplyFromServer@CBaldurMessage@@QAEEPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,           # stores reach /* 00D6 */ INT + 4
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sph_orig': 0x85E670,       # SPEC_MSG_HEADER_LENGTH (asserted = 3)
        'sph_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chit = blk_alloc(0x1034)   # CChitin, +0x1032/+0x1033 session bytes
    pmsg = blk_alloc(0x10)
    args = [blk_alloc(4) for _ in range(2)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [(f'a{i}', args[i - 1], 4, 'val') for i in range(1, 3)])
    m.set_arg('a1', 0, pack('<I', pmsg))
    m.set_arg('a2', 0, pack('<I', 0x51))   # dwSize, unread on both sides

    # -- image constants (asserted, never planted) ------------------------
    got = struct.unpack('<I', m.uc.mem_read(a('sph'), 4))[0]
    assert got == 3, f'sph: {got:#x} != 3'

    if side == 'ours':
        import layout
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        # exe-image facts from the listing (0xd4/0xd5/0xd6)
        assert bm['m_bDialogReplyReturned'][0] == 0xD4
        assert bm['m_bDialogReplyValue'][0] == 0xD5
        assert bm['m_nDialogReplyUpdates'][0] == 0xD6

    # -- plants (identical on both sides) ---------------------------------
    m.uc.mem_write(a('chitin'), pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, pack('<B', inp['open']))
    m.uc.mem_write(chit + 0x1033, pack('<B', inp['hosting']))
    m.uc.mem_write(pmsg + 3, pack('<B', inp['value']))
    # this-lane pre-plants so the TRUE / 5 stores are visible even when
    # they overwrite 0 (m_bDialogReplyValue would otherwise already be
    # the reply byte in the 0 set)
    m.uc.mem_write(this + 0xD4, pack('<B', 0xAA))
    m.uc.mem_write(this + 0xD5, pack('<B', 0xBB))
    m.uc.mem_write(this + 0xD6, pack('<I', 0xCCCCCCCC))

    # -- stubs -------------------------------------------------------------
    if side == 'ours':
        # exe inlines both getters ([chit+0x1032]/[chit+0x1033] byte
        # loads); ours calls them out-of-line -- stubs ret the planted
        # bytes so both sides read the same lanes.
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['hosting']},
                    'inline_ok': True})
    return m


SETS = {
    # reply byte 0: triplet stores visible over the 0xAA/0xBB/0xCCCCCCCC
    # pre-plant, returns 0
    'reply-0': dict(open=1, hosting=0, value=0),
    # reply byte 1: same stores, returns 1
    'reply-1': dict(open=1, hosting=0, value=1),
    # hosting = 2: exe `cmp bl, 1` and ours `== TRUE` both treat non-1
    # hosting as not-host -> the handler proceeds and stores
    'hosting-2': dict(open=1, hosting=2, value=1),
    # FLIP: GetSessionOpen ret 1 -> 0 -> bail arm, no member stores
    'closed': dict(open=0, hosting=0, value=1),
    # hosting == TRUE: second guard arm bails (ours short-circuits after
    # the open check on this arm's sibling 'closed': one call, not two)
    'hosting': dict(open=1, hosting=1, value=1),
}
