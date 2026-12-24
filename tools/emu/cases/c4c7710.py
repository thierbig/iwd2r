"""0x4C7710 CGameJournal::SaveAll -- recovered-but-unverified (Task 223).

exe (disasm, vanilla iwd2.exe):
    edi = this; esi = iChapter 0..6
    004C7716  mov eax, [edi+4]        ; m_aChapters.m_pData (CPtrArray)
    004C7719  mov ecx, [eax+esi*4]    ; chapter list pointer
    004C771C  mov eax, [ecx+4]        ; list m_pNodeHead (GetHeadPosition)
    004C771F  test eax, eax
    004C7721  je 0x4c772b             ; empty chapter -> SKIP Save
    004C7723  push esi                ; Save(iChapter)
    004C7724  mov ecx, edi
    004C7726  call 0x4c7740           ; CGameJournal::Save
    004C772B  inc esi / cmp esi,7 / jl

Ours (src/CGameJournal.cpp SaveAll) called Save unconditionally -- the
exe guard is a source-level gap.  FIXED this task: ours now guards on
`m_aChapters[iChapter] != NULL && GetHeadPosition() != NULL`.  The exe
derefs the slot with no NULL check (UB at 0x4C771C); ours keeps the NULL
guard, so a NULL-slot set is not emulatable and not included.

Compare lane = the stubbed Save callee: call COUNT and pushed iChapter
must match on both sides (draw-function doctrine: calls+ret lane).  The
lists are never walked because Save is stubbed; a fake node gives each
non-empty list a non-NULL head.  List blobs are planted (hidden from
final_state); SaveAll itself stores nothing, so the compared lane is
calls-only.

Sets (expected Save call count):
    all7       none empty         -> 7 calls
    two-empty  chapters 2,5 empty -> 5 calls
    one        only chapter 0     -> 1 call
    none       all empty          -> 0 calls
"""
import struct

SETS = {
    'all7': dict(empty=frozenset()),
    'two-empty': dict(empty=frozenset((2, 5))),
    'one': dict(empty=frozenset((1, 2, 3, 4, 5, 6))),
    'none': dict(empty=frozenset(range(7))),
}

CASE = {
    'name': 'CGameJournal::SaveAll',
    'short': 'CGameJournal-SaveAll',
    'exe': 0x4C7710,
    'ours': ('map', '?SaveAll@CGameJournal@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'save_orig': 0x4C7740,
        'save_ours': ('map', '?Save@CGameJournal@@QAEXH@Z'),
        'vt_orig': 0x84C4E8,   # CTypedPtrList<CPtrList, CGameJournalEntry*>
        'vt_ours': ('map',
                    '??_7?$CTypedPtrList@VCPtrList@@PAVCGameJournalEntry@@'
                    '@@6B@'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.add_stub({
        'name': 'CGameJournal::Save', 'kind': 'code',
        'addr': addrs['save_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4, 'arg_masks': [0],
        'default': {'ret': 0},
    })

    if side == 'orig':
        off_pd = 0x4     # exe m_aChapters: m_pData at this+4 (c4c7220)
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        member = layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
        pd_in_array = layout.our_offsets(
            pdb, 'CArray<CObject *,CObject *>', sizeof=0x14)['m_pData'][0]
        off_pd = member + pd_in_array

    slots = blk_alloc(7 * 4)
    w = m.uc.mem_write
    w(this + off_pd, struct.pack('<I', slots))
    for i in range(7):
        lst = blk_alloc(0x10)
        w(slots + i * 4, struct.pack('<I', lst))
        w(lst, struct.pack('<I', addrs['vt_' + side]))   # vptr
        if i not in inp['empty']:
            fake = blk_alloc(0xC)      # head != NULL; never walked
            w(lst + 0x4, struct.pack('<I', fake))        # m_pNodeHead
    return m
