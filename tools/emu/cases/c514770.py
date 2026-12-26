"""0x514770 CMessageWeaponImmumityUpdate::CMessageWeaponImmumityUpdate
(evidence docs/evidence/514770.md).

exe shape (iwd2.exe, scratch listing):
  thiscall, this in ECX only -- the three stack params are pSprite(+4),
  caller(+8), target(+0xC) at entry.  VC6 INLINED the CMessage base ctor:
  0x514796 mov [esi],0x847b40 (base vtable), 0x51479c mov [esi+8],eax /
  mov [esi+4],ecx with eax=[esp+0x18]=caller (4 pushes) -> m_sourceId
  (+8) and ecx=[esp+0x20]=target (5 pushes) -> m_targetId (+4).  The
  m_weaponImmunities member (this+0xC) is default-constructed through
  the out-of-line CImmunitiesWeapon/CList base ctor 0x7fb239
  (0x5147b1, pushed blockSize 0xA=10): zeroes the five CList members
  (+4/+8/+0xC/+0x10/+0x14), stores the base vtable 0x85f9a0 and
  m_nBlockSize=10 at +0x18, ret 4 -- then 0x5147b6 mov [edi],0x848508
  (final imm vtable) and 0x5147c0 mov [esi],0x84d52c (final message
  vtable).  0x5147bc-cc: eax=[esp+0x1c]=pSprite (6 net dwords after the
  helper's ret 4); non-NULL -> 0x5147cf add eax,0xb24 (m_derivedStats
  0x920 + m_cImmunitiesWeapon 0x204) and call operator= 0x4E7150 with
  ecx=this+0xC, eax=pSprite+0xB24.  ret 0xC.  The SEH frame writes the
  EH-state byte to scratch below the return address ([E-4]).

ours (src/CMessage.cpp ?CMessageWeaponImmumityUpdate@@QAE@PAVCGameSprite@@HH@Z)
is the same semantics: CMessage(caller, target) base init (out-of-line
real call -- vptr_norm zaps the vtable stores both sides), inline
CList ctor chain for m_weaponImmunities (NSDMI zeros + m_nBlockSize =
10; compat/mfc_list.h stores the block size for layout parity, its
ctor comment cites the exe store), then the same conditional
pSprite->GetDerivedStats()->m_cImmunitiesWeapon assign.

Stubs:
- CImmunitiesWeapon::operator= at the boundary on BOTH sides (exe
  0x4E7150, ours ??4CImmunitiesWeapon@@QAEAAV0@ABV0@@Z; thiscall nargs
  1 pop 4, arg_masks [None, None] -- receiver dst and stack arg src
  both compared for real).  The internal source-list walk (head read
  at [arg+4], per-node operator-new of 0xE bytes) lives inside the
  stubbed member (c515210 doctrine): with an empty src list the real
  bodies are write-silent, so the boundary stub makes the src ARG the
  compared observable.  src = pSprite+0xB24 on both sides -- exe
  frozen 0x920+0x204, ours' live-PDB chain through the GetDerivedStats
  stub ret (+ the compiled member offset) -- so a wrong ours-side
  offset chain breaks the arg compare.  Container internals are
  listing-verified; operator= is its own ported function
  (src/CImmunities.cpp) with its own coverage.
- CGameSprite::GetDerivedStats ours-side only, inline_ok=True (the exe
  inlines the accessor as 0x5147cf add eax,0xb24); ret = spr +
  live-PDB m_derivedStats.  CGameSprite/CDerivedStats are Bart's lane
  -- read-only here, no fixes expected either way.

Fixture notes:
- this_size 0x28 = 0xC CMessage header + 0x1C CImmunitiesWeapon
  (CDerivedStats.h pins m_cImmunitiesWeapon at 0x204 in a 0x220
  member; compat CList is the MFC 0x1C layout incl. m_nBlockSize
  +0x18).  'members' () -- the ctor writes the whole object.
- vptr_norm=True: both sides store two-level vtables (exe base
  0x847b40 -> final 0x84d52c; imm helper 0x85f9a0 -> final 0x848508;
  ours' out-of-line base ctor + inline CList chain do the same).
- returns 'void': eax at exit is path-dependent junk both sides.
- NULL-pSprite set proves the assign arm is skipped (operator= calls
  0/0, imm block untouched after its init); the two non-NULL sets call
  it 1/1 against two distinct sprite blobs with varied caller/target.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageWeaponImmumityUpdate::CMessageWeaponImmumityUpdate',
    'short': 'ctor stores caller/target ids, default-constructs '
             'm_weaponImmunities, copies the sprite weapon immunities',
    'exe': 0x514770,
    'ours': ('map', '??0CMessageWeaponImmumityUpdate@@QAE@PAVCGameSprite@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageWeaponImmumityUpdate',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'oeq_orig': 0x4E7150,
        'oeq_ours': ('map', '??4CImmunitiesWeapon@@QAEAAV0@ABV0@@Z'),
        'gds_ours': ('map', '?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    spr = blk_alloc(0x30)                  # pSprite blob, same addr both sides
    spr2 = blk_alloc(0x30)                 # second blob for set 'copy2'
    ps = {'spr': spr, 'spr2': spr2}.get(inp['ps'], inp['ps'])
    args = blk_alloc(12)                   # 3 val cells: ps/caller/target
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSprite', args + 0, 4, 'val'),
                 ('caller', args + 4, 4, 'val'),
                 ('target', args + 8, 4, 'val')])
    m.uc.mem_write(args + 0, pack('<I', ps))
    m.uc.mem_write(args + 4, pack('<I', inp['caller']))
    m.uc.mem_write(args + 8, pack('<I', inp['target']))

    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'CImmunitiesWeapon::operator=', 'kind': 'code',
                'addr': addrs['oeq_' + which], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # receiver dst (this+imm_rel) and stack arg src
                # (pSprite+0xB24) compared for real
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        dstats = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]
        m.add_stub({'name': 'CGameSprite::GetDerivedStats', 'kind': 'code',
                    'addr': addrs['gds_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    # ret &m_derivedStats of whichever sprite is the
                    # receiver (copy2 passes spr2)
                    'ret_by_ecx': {spr: {'ret': spr + dstats},
                                   spr2: {'ret': spr2 + dstats}}})
    return m


SETS = {
    # NULL pSprite: no operator=, imm member stays at its constructed state
    'null': dict(ps=0, caller=0x111, target=0x222),
    # sprite non-NULL: one operator= with src pSprite+0xB24 both sides
    'copy': dict(ps='spr', caller=0x3333, target=0x4444),
    # second blob + varied ids: same call shape, different src base
    'copy2': dict(ps='spr2', caller=0x55556666, target=0x77778888),
}
