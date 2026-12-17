"""0x42E630 CBaldurMessage::OnUpdateCharacterSlotReply(INT nMsgFrom,
BYTE* pData, DWORD dwSize) -> BOOLEAN (thiscall).

Guard arms driven: session closed (byte g_pChitin+0x1032 == 0) returns FALSE
with no object-array/TLK/sound work; open session with hasCharacterInfo
(pData[5]) != 1 returns TRUE immediately after the spec-header slot read.
The full hasCharacterInfo == 1 reply path (GetDeny/marshal/new CGameSprite/
Unmarshal/ChangeEntry/animation/portrait/TLK override) is left undriven --
it is the multi-fixture G5/G2/G4 composite the survey ranks separately.
"""

import struct

CHITIN = 0x1C000000
GAME = 0x1A000000

CASE = {
    'name': 'CBaldurMessage::OnUpdateCharacterSlotReply',
    'short': 'BaldurMessage::OnUpdateCharacterSlotReply',
    'exe': 0x42E630,
    'ours': ('map', '?OnUpdateCharacterSlotReply@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    pf = blk_alloc(4)
    psz = blk_alloc(4)
    pdata = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('nMsgFrom', pf, 4, 'val'), ('pData', pdata, 0x40, 'ref'),
                 ('dwSize', psz, 4, 'val')])
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp.get('msgfrom', 1)))
    m.set_arg('dwSize', 0, struct.pack('<I', inp.get('dwsize', 0x20)))
    m.uc.mem_map(CHITIN, 0x3000)
    m.uc.mem_map(GAME, 0x6000)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', CHITIN))
    # cNetwork.m_bConnectionEstablished absolute offset 0x1032 both images
    m.uc.mem_write(CHITIN + 0x1032, struct.pack('<B', inp.get('gso', 1)))
    # CBaldurChitin::m_pObjectGame at 0x1C54 both images
    m.uc.mem_write(CHITIN + 0x1C54, struct.pack('<I', GAME))
    blob = bytearray(0x40)
    blob[0:3] = b'\x01\x02\x03'
    struct.pack_into('<h', blob, 3, inp.get('slot', 0))
    blob[5] = inp.get('haschar', 0)
    m.uc.mem_write(pdata, bytes(blob))
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': GAME}, 'inline_ok': True})
    return m


SETS = {
    'session-closed': dict(gso=0, haschar=1, slot=1),
    'session-closed-nohas': dict(gso=0, haschar=0, slot=2),
    'open-haschar0': dict(gso=1, haschar=0, slot=1),
    'open-haschar2': dict(gso=1, haschar=2, slot=5, msgfrom=-1),
    'open-haschar-ff': dict(gso=1, haschar=0xFF, slot=-32768, dwsize=0x29A),
}
