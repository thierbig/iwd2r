"""0x515BA0 CMessageStoreMarkup::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);      (never fires here)
    *dwSize = RESREF_SIZE + 3 * sizeof(LONG);          (= 0x14; RESREF_SIZE
                                                        is 8 -- the exe
                                                        stores the literal)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (.data global, exe
                                                        [0x8ABE0C]; both
                                                        images carry their
                                                        own real value, never
                                                        fires here)
    cnt = 0;
    memcpy(*pData + cnt, m_store.GetResRef(), 8);      (exe: call CResRef::
                                                        GetResRef 0x78AA20
                                                        then two dword mov
                                                        pairs [ret]/[ret+4]
                                                        -> *pData+0..7;
                                                        ours: the same real
                                                        out-of-line call
                                                        ?GetResRef@CResRef@@
                                                        QBEPBEXZ -- the
                                                        stub returns the
                                                        m_store byte address
                                                        on both sides, so the
                                                        copied bytes are the
                                                        planted ones)
    *pData+8  = m_nBuyMarkUp;                          (this +0x14)
    *pData+0xC = m_nSellMarkDown;                      (this +0x18)
    *pData+0x10 = m_nAdditionalMarkDown;               (this +0x1C)
    UTIL_ASSERT(cnt == *dwSize);                       (cnt folded to 0x14 by
                                                        the compiler -- the
                                                        exe re-compares
                                                        *dwSize against the
                                                        literal; cannot fire)

The c504c40 family shape: pure byte-shuffle Marshal, no Find, no
CStrings, one out-of-line helper call each side (GetResRef).  m_store
(CResRef, this+0xC, 8 bytes) is read-only -- it keeps its planted bytes;
everything this body writes lands in the *pData block and *dwSize, all
compared by the state check.  dwSize must be pre-planted with a
*different* value: the body overwrites it with 0x14 on both sides, which
is the interesting pin (the tail assert compares *dwSize, not cnt's
register).  The two exits are the assert halt (never driven) and ret 8.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build().
STORE_OFF_ORIG = 0xC       # CResRef m_store (exe constant)

CASE = {
    'name': 'CMessageStoreMarkup::MarshalMessage',
    'short': 'MessageStoreMarkup::Marshal',
    'exe': 0x515BA0,
    'ours': 'CMessageStoreMarkup::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreMarkup',
    'this_size': 0x20,                      # 0xC m_store(8) + 3 LONGs
    'members': ('m_nBuyMarkUp', 'm_nSellMarkDown',
                'm_nAdditionalMarkDown'),
    'field_mapped': True,
    'extra': {'getresref_orig': 0x78AA20,
              'getresref_ours': ('map', '?GetResRef@CResRef@@QBEPBEXZ'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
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
    pp = blk_alloc(4)                     # BYTE** pData
    pbuf = blk_alloc(0x20)                # the wire buffer it points at
    pdw = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.uc.mem_write(pp, struct.pack('<I', pbuf))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwSize0']))
    m.set_this(store_off, inp['store'])               # m_store bytes, read-only
    for name, off in (('m_nBuyMarkUp', 0x14), ('m_nSellMarkDown', 0x18),
                      ('m_nAdditionalMarkDown', 0x1C)):
        val = inp[name] & 0xFFFFFFFF if isinstance(inp[name], int) else 0
        m.set_this(off, struct.pack('<I', val))

    # both sides really call GetResRef (out-of-line on both); it returns
    # &m_resRef == the CResRef itself, i.e. this + store_off both sides
    m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                'addr': addrs['getresref_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': this + store_off}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    'plain': dict(store=b'AR1000\x00\x00',
                  m_nBuyMarkUp=110, m_nSellMarkDown=55,
                  m_nAdditionalMarkDown=0, dwSize0=0xDEADBEEF),
    'negative': dict(store=b'STORE01\x00',
                     m_nBuyMarkUp=-1, m_nSellMarkDown=-0x80000000,
                     m_nAdditionalMarkDown=-2, dwSize0=0),
    'empty-store': dict(store=b'\x00' * 8,
                        m_nBuyMarkUp=0x7FFFFFFF, m_nSellMarkDown=-0x7FFFFFFF,
                        m_nAdditionalMarkDown=0x12345678, dwSize0=0x99),
    'high-bytes': dict(store=b'\xFF' * 8,
                       m_nBuyMarkUp=0, m_nSellMarkDown=1,
                       m_nAdditionalMarkDown=-1, dwSize0=0x14),
    'dwsize-already-14': dict(store=b'MARKUP01',
                              m_nBuyMarkUp=200, m_nSellMarkDown=100,
                              m_nAdditionalMarkDown=50, dwSize0=0x14),
}
