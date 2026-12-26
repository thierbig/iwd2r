"""Differential case for CVoice::~CVoice
(exe 0x7AAB70, evidence docs/evidence/7AAB70.md).

exe shape (thiscall ret 0, SEH frame, vptr store 0x85E6D4):
  edi = [esi+4]                        ; m_pSound
  if m_pSound:
    eax = [edi+0x58]                   ; CSound::pSoundBuffer (exe offset 0x58)
    if eax: push eax; call [eax+8]     ; COM Release (push-this stdcall)
           [edi+0x58] = 0
  else:
    eax = [esi+8]                      ; CVoice::m_pSoundBuffer
    if eax: push eax; call [eax+8]     ; COM Release (push-this stdcall)
           [esi+8] = 0

ours (map ??1CVoice@@UAE@XZ 0x84D340, verified same, vptr 0xC7E200):
  same branches; Release vcall is ecx-this __thiscall (mov eax,[ecx];
  call [eax+8], no stack arg) because our IDirectSoundBuffer shim declares
  plain virtuals; [m_pSound+0x58] = 0 / [this+8] = 0 identical.

The COM buffer object and its vtable are fake per side: [buf] = vt,
[vt+8] = STUB_PAGE sentinel, Release stubbed through the sentinel on both
sides (per-side conv: exe cdecl push-this pop 4, ours thiscall pop 0).
Slot +8 is the Release slot on BOTH sides (exe COM layout and our shim
agree there; GetStatus differs, see c7aabf0).

Fixture notes:
- fakeCSound lives on the preseeded heap so the dtor's [m_pSound+0x58] = 0
  store lands on a compared lane (blk_alloc scratch is 'other').
- CSound::pSoundBuffer offset: exe literal 0x58; ours read LIVE from the
  build PDB via layout.our_offsets (CSound.h marks it #guess).
- m_pSound NULL but m_pSoundBuffer set exercises the else-branch; both
  branches record the released pointer, so parity is compared via the
  stub record + the nulled pointer lanes.
- vptr_norm: both sides store an image-local vtable on this.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVoice::~CVoice',
    'short': 'CVoice::dtor',
    'exe': 0x7AAB70,
    'ours': ('map', '??1CVoice@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x14,         # vptr + m_pSound + m_pSoundBuffer + m_nChannel + m_nPriority
    'members': (),
    'field_mapped': False,
    'extra': {},
    'vptr_norm': True,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, STUB_PAGE, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # fake COM IDirectSoundBuffer: vptr -> fake vtable, Release slot +8
    fakevt = blk_alloc(0x10)
    fakeDSB = blk_alloc(0x10)
    sentinel = STUB_PAGE + 0x100
    m.uc.mem_write(fakeDSB, struct.pack('<I', fakevt))
    m.uc.mem_write(fakevt + 8, struct.pack('<I', sentinel))

    if side == 'orig':
        off_psb = 0x58           # exe: CSound::pSoundBuffer at +0x58
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        off_psb = layout.our_offsets(pdb, 'CSound')['pSoundBuffer'][0]

    # heap lane so the dtor's [m_pSound+0x58] = 0 store is compared
    fakeCSound = m.preseed_heap(0x80, b'\0' * 0x7F, 0)
    sound = fakeCSound if inp['sound_set'] else 0
    m.uc.mem_write(this + 4, struct.pack('<I', sound))
    if sound:
        buf = fakeDSB if inp['buffer_set'] else 0
        m.uc.mem_write(sound + off_psb, struct.pack('<I', buf))
    m.uc.mem_write(this + 8,
                   struct.pack('<I', fakeDSB if inp['voice_buffer_set'] else 0))

    # exe: COM stdcall (push this, callee pops 4). ours: shim __thiscall
    # (this in ecx, no stack arg). Same sentinel, per-side conv.
    conv, nargs, pop = (('cdecl', 1, 4) if side == 'orig'
                        else ('thiscall', 0, 0))
    m.add_stub({'name': 'IDirectSoundBuffer::Release', 'kind': 'code',
                'addr': sentinel, 'conv': conv, 'nargs': nargs, 'pop': pop,
                'default': {'ret': 1}})
    return m


SETS = {
    # m_pSound set with its buffer: Release through the m_pSound branch;
    # m_pSoundBuffer also set but must NOT be touched (branch precedence)
    'dtor-sound-buffer': dict(sound_set=True, buffer_set=True,
                              voice_buffer_set=True),
    # m_pSound set but its buffer NULL: no Release at all, no fallback
    # to m_pSoundBuffer
    'dtor-sound-null-buffer': dict(sound_set=True, buffer_set=False,
                                   voice_buffer_set=True),
    # m_pSound NULL, m_pSoundBuffer set: Release through the else-branch
    'dtor-voice-buffer': dict(sound_set=False, buffer_set=False,
                              voice_buffer_set=True),
    # both NULL: no calls, no stores
    'dtor-both-null': dict(sound_set=False, buffer_set=False,
                           voice_buffer_set=False),
}
