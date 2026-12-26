"""Differential case for CVoice::IsSoundPlaying
(exe 0x7AABF0, evidence docs/evidence/7AABF0.md).

exe shape (thiscall ret 0, BOOL):
  eax = [esi+4]                       ; m_pSound
  if m_pSound:                        ; CSound::IsSoundPlaying INLINED here
    eax = [eax+0x58]                  ; CSound::pSoundBuffer
    if NULL -> and eax,0xff; and eax,1 ; return 0, no vcall
    mov ecx,[eax]; lea edx,[esp+4]; push edx; push eax
    call [ecx+0x24]                   ; COM GetStatus (push-this stdcall, ret 8)
    mov eax,[esp+4]; and eax,0xff; and eax,1   ; dwStatus & DSBSTATUS_PLAYING
  else:
    eax = [esi+8]                     ; CVoice::m_pSoundBuffer
    if NULL -> push 0/0x8BAB8C/0x8BAB60/0x868; call 0x780C00 (UtilAssert,
              line 2152 -- NOT DRIVEN: noreturn stub records image-local
              string pointers, c4022e0/c405f60 precedent)
    call [ecx+0x24]                   ; COM GetStatus, same inline tail

ours (map ?IsSoundPlaying@CVoice@@QAEHXZ 0x84D470, verified same):
  m_pSound path is a call to REAL CSound::IsSoundPlaying (ILT 0x409705 ->
  0x7D57C0; exe inlines it -- allowed asymmetry, real code over the same
  preseeded fakeCSound); its body reads [ecx+0x58], NULL -> xor eax,eax,
  else GetStatus vcall. NULL-m_pSoundBuffer arm: UtilAssert noreturn, NOT
  DRIVEN. GetStatus vcall is ecx-this __thiscall (mov eax,[ecx];
  lea edx,[ebp-4]; push edx; call [eax+0x18]) because our dsound_shim
  IDirectSoundBuffer declares plain virtuals: GetStatus lands at vtable
  slot +0x18 (shim header orders Play/GetStatus/Lock early) vs the exe's
  real COM layout slot +0x24 -- ABI plumbing, not a semantic diff; the
  recorded traffic is identical (this = buffer, arg = &dwStatus).

Fixture: fake COM buffer + vtable per side, GetStatus sentinel at the
side's own slot (exe +0x24, ours +0x18) = STUB_PAGE+0x200, stubbed with
per-side conv (exe cdecl nargs2 pop8, writes &dwStatus = slot 1; ours
thiscall nargs1 pop4, same writes slot 1). fakeCSound read-only here.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVoice::IsSoundPlaying',
    'short': 'CVoice::IsSoundPlaying',
    'exe': 0x7AABF0,
    'ours': ('map', '?IsSoundPlaying@CVoice@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x14,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, STUB_PAGE, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # fake COM IDirectSoundBuffer + vtable; GetStatus sentinel at the
    # side's own slot (exe COM layout +0x24, ours dsound_shim +0x18)
    fakevt = blk_alloc(0x28)
    fakeDSB = blk_alloc(0x10)
    sentinel = STUB_PAGE + 0x200
    slot = 0x24 if side == 'orig' else 0x18
    m.uc.mem_write(fakeDSB, struct.pack('<I', fakevt))
    m.uc.mem_write(fakevt + slot, struct.pack('<I', sentinel))

    if side == 'orig':
        off_psb = 0x58           # exe: CSound::pSoundBuffer at +0x58
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_psb = layout.our_offsets(pdb, 'CSound')['pSoundBuffer'][0]

    fakeCSound = blk_alloc(0x80)          # read-only: [+0x58] read both paths
    sound = fakeCSound if inp['sound_set'] else 0
    m.uc.mem_write(this + 4, struct.pack('<I', sound))
    if sound:
        buf = fakeDSB if inp['buffer_set'] else 0
        m.uc.mem_write(sound + off_psb, struct.pack('<I', buf))
    m.uc.mem_write(this + 8,
                   struct.pack('<I', fakeDSB if inp['voice_buffer_set'] else 0))

    # exe: COM stdcall (push this + &dwStatus, callee pops 8). ours: shim
    # __thiscall (this in ecx, &dwStatus pushed, callee pops 4). Same
    # recorded traffic: slot 0 = buffer, slot 1 = &dwStatus.
    conv, nargs, pop = (('cdecl', 2, 8) if side == 'orig'
                        else ('thiscall', 1, 4))
    m.add_stub({'name': 'IDirectSoundBuffer::GetStatus', 'kind': 'code',
                'addr': sentinel, 'conv': conv, 'nargs': nargs, 'pop': pop,
                'writes': [(1, [(inp['status'], 4)])],
                'default': {'ret': 0}})
    return m


SETS = {
    # m_pSound set with buffer: exe inlines CSound::IsSoundPlaying,
    # ours calls it REAL; GetStatus returns DSBSTATUS_PLAYING -> 1
    'sound-playing': dict(sound_set=True, buffer_set=True,
                          voice_buffer_set=True, status=1),
    # same path, status 0 (DSBSTATUS_STOP) -> 0
    'sound-stopped': dict(sound_set=True, buffer_set=True,
                          voice_buffer_set=False, status=0),
    # m_pSound set but its buffer NULL: return 0, no vcall on either side
    'sound-null-buffer': dict(sound_set=True, buffer_set=False,
                              voice_buffer_set=True, status=1),
    # m_pSound NULL, m_pSoundBuffer set: direct GetStatus on it -> 1
    'voice-buffer-playing': dict(sound_set=False, buffer_set=False,
                                 voice_buffer_set=True, status=1),
    # same path, status 0 -> 0
    'voice-buffer-stopped': dict(sound_set=False, buffer_set=False,
                                 voice_buffer_set=True, status=0),
    # both pointers NULL -> UtilAssert noreturn on both sides, NOT DRIVEN
    # (image-local string args; c4022e0 / c405f60 precedent)
}
