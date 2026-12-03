"""0x4F5400 CMessageContinueDialog::CMessageContinueDialog(11 args) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5400.md, ret 0x2C = 11 stack args):
base vtable 0x847B40 -> +0, arg11 -> +4 AND +8, empty-string singleton
PTR_DAT_008c1758 -> +0xC and +0x20, then the members -- arg2 -> +0x14,
arg1 -> +0x10, derived vtable 0x84905C -> +0, arg3 -> +0x18,
CString operator= 0x7FCD07 on m_name (call at 0x4f5470), arg5 -> +0x1C,
operator= on m_nextDialog (0x4f5483), arg7 -> +0x24, arg9 -> +0x2C,
arg8 -> +0x28, arg10 byte -> +0x30.  The two operator= calls ARE the
ctor-initializer m_name(name) / m_nextDialog(nextDialog) (parity_waiver
i072: both sites call 0x7FCD07).  Ours (src/CMessage.cpp:13968) stores
the same eleven through the same offsets but shapes differ three ways,
all final-state-neutral: (a) ours calls the real CMessage(H,H) base ctor
0x66f260 for the +0/+4/+8 stores instead of inlining them and stores the
derived vtable 0xc5d2e8 right after the base call instead of at the end
(vptr_norm zeroes both); (b) the empty-singleton pre-stores at +0xC/+0x20
have no ours counterpart -- each side's singleton address differs anyway;
(c) ours uses the CString copy ctor 0x8fd7b0 per member and stores
arg9/+0x2C before arg8/+0x28 where vanilla stores +0x2C after +0x28.

Both string sites are stubbed as the SAME primitive on both sides --
'CString::assign', action assign_ecx: store the 4-byte CString object
word (m_pchData) at [ECX], return ECX.  The real bodies (exe operator=
0x7FCD07 refcount dance, ours copy ctor 0x8fd7b0) both reduce to exactly
that store; internals stay out of the case by construction and the
recorded (this+0xC, src) / (this+0x20, src) calls pin WHERE each member
lives and in what order the two assigns run.  CString objects are
4-byte m_pchData pointers into deterministic data blocks, so the
assigned values are comparable sentinels.

Returns 'ptr' -- MSVC ctors hand `this` back in EAX.  sizeof 0x34 both
sides (highest store +0x30 byte; ours CMessage.h:808).
"""

CASE = {
    'name': 'CMessageContinueDialog::CMessageContinueDialog',
    'short': 'MsgContinueDialog::ctor',
    'exe': 0x4F5400,
    'ours': ('map', '??0CMessageContinueDialog@@QAE@HHIABVCString@@H0HHHEH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x34,
    'members': (),
    'field_mapped': False,
    'extra': {'csa_orig': 0x7FCD07,
              'csa_ours': ('map', '??0CString@@QAE@ABV0@@Z')},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x34)
    # CString args arrive by reference: each is a 4-byte m_pchData pointer
    # into its own deterministic data block (same addresses both sides).
    name_data = blk_alloc(16)
    name_obj = blk_alloc(4)
    if inp.get('alias'):
        dlg_data, dlg_obj = name_data, name_obj      # one object, both members
    else:
        dlg_data = blk_alloc(16)
        dlg_obj = blk_alloc(4)
    lits = {k: blk_alloc(4) for k in
            ('entryIndex', 'marker', 'nameColor', 'sourceSpriteId',
             'talkerIndex', 'characterIndex', 'nextEntryIndex', 'flag', 'id')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x34,
                [('entryIndex', lits['entryIndex'], 4, 'val'),
                 ('marker', lits['marker'], 4, 'val'),
                 ('nameColor', lits['nameColor'], 4, 'val'),
                 ('name', name_obj, 4, 'ref'),
                 ('sourceSpriteId', lits['sourceSpriteId'], 4, 'val'),
                 ('nextDialog', dlg_obj, 4, 'ref'),
                 ('talkerIndex', lits['talkerIndex'], 4, 'val'),
                 ('characterIndex', lits['characterIndex'], 4, 'val'),
                 ('nextEntryIndex', lits['nextEntryIndex'], 4, 'val'),
                 ('flag', lits['flag'], 4, 'val'),
                 ('id', lits['id'], 4, 'val')])
    for k in lits:
        m.set_arg(k, 0, struct.pack('<I', inp.get(k, 0) & 0xFFFFFFFF))
    m.set_arg('name', 0, struct.pack('<I', name_data))
    m.set_arg('nextDialog', 0, struct.pack('<I', dlg_data))
    # sentinel bytes in the data blocks -- nothing reads them (the stub
    # copies only the object word) but the values show up in dumps
    m.uc.mem_write(name_data, b'NAME\0\0\0\0\x0b\0\0\0' + b'\0' * 4)
    m.uc.mem_write(dlg_data, b'DLG\0\0\0\0\0\0\x03\0\0\0' + b'\0' * 3)
    # both sides: the identical assign primitive at their own string body
    m.add_stub({'name': 'CString::assign', 'kind': 'code',
                'addr': addrs['csa_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx'})
    return m


SETS = {
    # ordinary mid-dialog continue: distinct members, positive ids.
    # nameColor must sit ABOVE both image spans (ours maps ~0x142C000):
    # vptr_norm zaps this/heap writes whose value falls inside the running
    # image, so a small COLORREF-looking value would be zeroed on one side
    # only and show as a phantom final-state diff at +0x18.
    'set1-basic': dict(entryIndex=5, marker=100, nameColor=0x20FF8040,
                       sourceSpriteId=3, talkerIndex=7, characterIndex=1,
                       nextEntryIndex=6, flag=1, id=42),
    # all-zero everything: empty strings, id 0
    'set2-zeros': dict(),
    # LONG extremes, all-ones color, flag byte 0xFF, id 0xFFFFFFFF
    'set3-extremes': dict(entryIndex=0x7FFFFFFF, marker=0xFFFFFFFF,
                          nameColor=0xFFFFFFFF, sourceSpriteId=0x80000000,
                          talkerIndex=0xFFFFFFFF, characterIndex=0x7F7F7F7F,
                          nextEntryIndex=0x80000001, flag=0xFF,
                          id=0xFFFFFFFF),
    # name and nextDialog are the SAME CString object: both +0xC and
    # +0x20 must receive that one pointer
    'set4-alias': dict(entryIndex=9, marker=3, alias=True, id=77),
    # id sentinel distinct from every other field: pins the both-+4/+8
    # stores of arg11 without any value collision
    'set5-id-pin': dict(entryIndex=0x0A0A0A0A, marker=0xB0B0B0B0,
                        nameColor=0x80000000, sourceSpriteId=0x11111111,
                        talkerIndex=0x22222222, characterIndex=0x33333333,
                        nextEntryIndex=0x44444444, flag=0x80, id=0x11223344),
}
