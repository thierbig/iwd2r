"""0x515C50 CMessageStoreMarkup::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;            (.data value 3, exe
                                                        loads [0x85e670])
    m_store = pData + cnt;                             (CResRef::operator=
                                                        (BYTE*) 0x78AC50,
                                                        sret form: this =
                                                        &m_store (this+0xC),
                                                        stack args = 8-byte
                                                        return scratch +
                                                        resRef pointer; both
                                                        sides run the REAL
                                                        out-of-line operator=
                                                        -- no stub -- so the
                                                        8 copied bytes are
                                                        verified by the state
                                                        compare, not taken on
                                                        faith from call args)
    cnt += 8;
    m_nBuyMarkUp        = *(LONG*)(pData + 0xB);       (this +0x14)
    m_nSellMarkDown     = *(LONG*)(pData + 0xF);       (this +0x18)
    m_nAdditionalMarkDown = *(LONG*)(pData + 0x13);    (this +0x1C)
    return TRUE;                                       (exe has NO trailing
                                                        cnt==*dwSize guard --
                                                        ours' source NOTE
                                                        matches; the only
                                                        other exit is the
                                                        assert halt, never
                                                        driven)

Wire layout: header C7C6C5 at +0..2 (skipped), 8 store bytes at +3,
three LONGs at +0xB/+0xF/+0x13.  dwSize is never read.  m_store keeps no
sentinel -- the whole point of running the real operator= is that the
planted wire bytes must LAND in m_store on both sides (compare covers
this+0xC..0x13), so sets carry distinct store bytes and the negative/
extreme LONG arms pin the sign handling of the three direct loads.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)` (always 1).
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build().
STORE_OFF_ORIG = 0xC       # CResRef m_store (exe constant)

CASE = {
    'name': 'CMessageStoreMarkup::UnmarshalMessage',
    'short': 'MessageStoreMarkup::Unmarshal',
    'exe': 0x515C50,
    'ours': 'CMessageStoreMarkup::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreMarkup',
    'this_size': 0x20,                      # 0xC m_store(8) + 3 LONGs
    'members': ('m_store', 'm_nBuyMarkUp', 'm_nSellMarkDown',
                'm_nAdditionalMarkDown'),
    'field_mapped': True,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              # ours-side CRT imports hit by the resref build (see stub below)
              'memcpy_ours': ('import', 'memcpy'),
              'memset_ours': ('import', 'memset')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        store_off = layout.our_offsets(pdb, 'CMessageStoreMarkup')['m_store'][0]
    else:
        store_off = STORE_OFF_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x20)
    pdata = blk_alloc(0x30)               # header +0..2, wire +3..
    dwsize = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('pData', pdata, 0x30, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 0x14))   # never read
    m.set_this(store_off, b'\xAA' * 8)                # sentinel, overwritten
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')        # spec header, skipped
    m.uc.mem_write(pdata + 3, inp['store'])           # 8 bytes -> m_store
    m.uc.mem_write(pdata + 0xB, struct.pack('<i', inp['m_nBuyMarkUp']))
    m.uc.mem_write(pdata + 0xF, struct.pack('<i', inp['m_nSellMarkDown']))
    m.uc.mem_write(pdata + 0x13,
                   struct.pack('<i', inp['m_nAdditionalMarkDown']))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    if side == 'ours':
        # ours' real operator=(BYTE*) calls CRT memset when the wire bytes
        # NUL out before RESREF_SIZE (MakeUpper's NUL-pad tail: jmp [IAT
        # slot]) -- machine.py maps the PE WITHOUT resolving imports, so an
        # un-stubbed `jmp [slot]` jumps to the slot's raw file RVA and
        # executes data (faulted at 0xc35ef1).  The exe inlines the same
        # zero-pad and hits no import, so this is mechanism divergence:
        # inline_ok keeps it out of the call streams (c44bd40/c435040
        # precedent) and 'fill' reproduces the real zero bytes onto
        # m_store so the state diff still verifies the pad.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'plain': dict(store=b'AR1000\x00\x00', m_nBuyMarkUp=110,
                  m_nSellMarkDown=55, m_nAdditionalMarkDown=0),
    'negative': dict(store=b'STORE01\x00', m_nBuyMarkUp=-1,
                     m_nSellMarkDown=-0x80000000, m_nAdditionalMarkDown=-2),
    'extreme': dict(store=b'\x00' * 8, m_nBuyMarkUp=0x7FFFFFFF,
                    m_nSellMarkDown=-0x7FFFFFFF,
                    m_nAdditionalMarkDown=0x12345678),
    'ff-store': dict(store=b'\xFF' * 8, m_nBuyMarkUp=0,
                     m_nSellMarkDown=1, m_nAdditionalMarkDown=-1),
    'mixed-store': dict(store=b'MaRkUp\x00\x01', m_nBuyMarkUp=200,
                        m_nSellMarkDown=100, m_nAdditionalMarkDown=50),
}
