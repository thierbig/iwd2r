// Small x86 code-patch helpers for the UI oracle cases: a five-byte jump
// written over the first bytes of an original or ported callee, restored when
// the scope ends. The Windows SDK declarations are repeated here because the
// cases include engine headers and so must not include <windows.h>.
#pragma once

#include <cstdint>
#include <cstring>

extern "C" __declspec(dllimport) int __stdcall VirtualProtect(void* address, unsigned long size,
    unsigned long newProtect, unsigned long* oldProtect);
extern "C" __declspec(dllimport) int __stdcall FlushInstructionCache(void* process, const void* address,
    unsigned long size);

namespace oracle_test {

inline void WriteCode(uintptr_t address, const void* bytes, size_t size)
{
    unsigned long oldProtect = 0;
    VirtualProtect(reinterpret_cast<void*>(address), static_cast<unsigned long>(size), 0x40, &oldProtect);
    std::memcpy(reinterpret_cast<void*>(address), bytes, size);
    FlushInstructionCache(reinterpret_cast<void*>(static_cast<uintptr_t>(-1)),
        reinterpret_cast<const void*>(address), static_cast<unsigned long>(size));
    unsigned long ignored = 0;
    VirtualProtect(reinterpret_cast<void*>(address), static_cast<unsigned long>(size), oldProtect, &ignored);
}

class EntryPatch {
public:
    EntryPatch() = default;
    EntryPatch(uintptr_t address, const void* target) { Install(address, target); }
    ~EntryPatch() { Restore(); }
    EntryPatch(const EntryPatch&) = delete;
    EntryPatch& operator=(const EntryPatch&) = delete;

    void Install(uintptr_t address, const void* target)
    {
        address_ = address;
        std::memcpy(saved_, reinterpret_cast<const void*>(address), sizeof(saved_));
        uint8_t code[5];
        code[0] = 0xE9;
        const int32_t displacement = static_cast<int32_t>(
            reinterpret_cast<uintptr_t>(target) - (address + sizeof(code)));
        std::memcpy(code + 1, &displacement, sizeof(displacement));
        WriteCode(address, code, sizeof(code));
        active_ = true;
    }

    void Restore()
    {
        if (!active_) {
            return;
        }
        WriteCode(address_, saved_, sizeof(saved_));
        active_ = false;
    }

private:
    uintptr_t address_ = 0;
    uint8_t saved_[5] = {};
    bool active_ = false;
};

// A probe is a never-called free function whose body calls one of our
// functions. Its first E8 (call rel32) names the compiled function, which is
// how a constructor or virtual method address is recovered without taking a
// pointer-to-member.
inline uintptr_t ResolveProbeCall(const void* probe)
{
    const uint8_t* code = static_cast<const uint8_t*>(probe);
    const uintptr_t base = reinterpret_cast<uintptr_t>(probe);
    for (size_t i = 0; i + 5 <= 96; i++) {
        if (code[i] != 0xE8) {
            continue;
        }
        int32_t displacement = 0;
        std::memcpy(&displacement, code + i + 1, sizeof(displacement));
        const uintptr_t target = base + i + 5 + static_cast<uintptr_t>(static_cast<intptr_t>(displacement));
        if (target >= 0x10000000u && target < 0x80000000u) {
            return target;
        }
    }
    return 0;
}

} // namespace oracle_test
