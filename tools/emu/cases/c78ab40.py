"""0x78AB40 BOOL CResRef::operator!=(const char* pName) const.

exe 0x78ab40..0x78ab91+ ret 4 (this=ecx, arg pName at entry [esp+4]):
pure loop, no calls, delta addressing (esi = pName - this, bytes read
as [esi+edx]/[edx] with edi=i). Deliberate signed/unsigned asymmetry,
matching the NOTE comments in src/CResRef.cpp:
- c1 from pName[i]: SIGNED bounds cmp al,0x61 / jl, cmp al,0x7a / jg
  and movsx ecx,al before sub 0x20 (0x78ab5c..0x78ab69);
- c2 from this->m_resRef[i]: UNSIGNED jb/ja and and eax,0xff before
  sub 0x20 (0x78ab6e..0x78ab7a).
Mismatch first -> mov eax,1 (TRUE, 0x78ab91); c1==0 after a match ->
xor eax,eax (FALSE, 0x78ab8a); surviving 8 matched chars falls out of
`cmp edi,8 / jb loop` to the same FALSE. Case-insensitive, 8-char cap,
no NUL short-circuit inside m_resRef (byte 7 still compared).

Ours (src/CResRef.cpp 0x78AB40) map ??9CResRef@@QBEHPBD@Z 0x6f2c40:
same loop with (signed char) c1 / BYTE c2 — the exe's asymmetry is
reproduced exactly (it is documented as deliberate, not a bug).

Zero stubs; pName buffer is 12 bytes so the cap-at-8 set can hold
differing bytes past the cap that must stay unread. Set6 is the
signed/unsigned witness: pName 0x80 -> movsx c1 = -128, m_resRef 0x80
-> and 0xff c2 = 128 -> compare unequal -> TRUE on BOTH images.
"""

CASE = {
    'name': 'CResRef::operator!=(const char*)',
    'short': '8-char loop, signed pName vs unsigned m_resRef bounds',
    'exe': 0x78AB40,
    'ours': ('map', '??9CResRef@@QBEHPBD@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    pbuf = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('p', pbuf, 12, 'ref')])
    m.uc.mem_write(this, inp['this_r'])
    m.uc.mem_write(pbuf, inp['pname'])
    return m


SETS = {
    'set1-exact-match': dict(this_r=b'AR1000\0\0', pname=b'AR1000\0\0\0\0'),
    'set2-case-insensitive': dict(this_r=b'AR1000\0\0', pname=b'ar1000\0\0\0\0'),
    'set3-differ-at-0': dict(this_r=b'AR1000\0\0', pname=b'XR1000\0\0\0\0'),
    'set4-differ-at-7': dict(this_r=b'AR1000\0\0', pname=b'AR1000\x01\0\0'),
    'set5-nul-at-2': dict(this_r=b'AR\0\0\0\0\0\0', pname=b'AR\0xyz\0\0'),
    'set6-high-bit-signed-unsigned': dict(this_r=b'\x80R1000\0\0',
                                          pname=b'\x80R1000\0\0\0\0'),
    'set7-cap-at-8': dict(this_r=b'AR1000ZZ', pname=b'AR1000ZZXY'),
    'set8-pname-nul-at-6': dict(this_r=b'AR1000\0\0', pname=b'AR100\0zz\0\0'),
}
