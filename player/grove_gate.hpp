#pragma once
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <bcrypt.h>
#include <array>
#include <filesystem>
#include <span>
#include <string>
#include <string_view>
#include <vector>
#pragma comment(lib, "bcrypt.lib")

namespace grove {
struct Pin { std::string_view name; std::string_view sha; };
class Sha256 {
    BCRYPT_ALG_HANDLE algorithm_ = nullptr;
    BCRYPT_HASH_HANDLE hash_ = nullptr;
public:
    Sha256() noexcept {
        if (BCryptOpenAlgorithmProvider(&algorithm_, BCRYPT_SHA256_ALGORITHM, nullptr, 0) >= 0 &&
            BCryptCreateHash(algorithm_, &hash_, nullptr, 0, nullptr, 0, 0) < 0)
            hash_ = nullptr;
    }
    Sha256(const Sha256&) = delete;
    Sha256& operator=(const Sha256&) = delete;
    ~Sha256() {
        if (hash_) BCryptDestroyHash(hash_);
        if (algorithm_) BCryptCloseAlgorithmProvider(algorithm_, 0);
    }
    bool update(const void* p, size_t n) noexcept {
        return hash_ && n <= MAXDWORD &&
            BCryptHashData(hash_, static_cast<PUCHAR>(const_cast<void*>(p)), static_cast<ULONG>(n), 0) >= 0;
    }
    bool matches(std::string_view expected) noexcept {
        UCHAR raw[32]{};
        if (expected.size() != 64 || !hash_ || BCryptFinishHash(hash_, raw, sizeof raw, 0) < 0) return false;
        constexpr char hex[] = "0123456789abcdef";
        for (size_t i = 0; i < sizeof raw; ++i) {
            if (expected[2*i] != hex[raw[i] >> 4] || expected[2*i+1] != hex[raw[i] & 15]) return false;
        }
        return true;
    }
};

#ifdef GROVE_SCRIPT
// Compare the source bytes handed to the compiler, including on a reload.
inline bool script_allowed(std::string_view name, std::string_view source) noexcept {
    static constexpr Pin scripts[] = {
#include "grove_scripts.inc"
    };
    for (const auto& pin : scripts) {
        if (name == pin.name) {
            Sha256 hash;
            return hash.update(source.data(), source.size()) && hash.matches(pin.sha);
        }
    }
    return false;
}
#else
// The static offline library is shared with the menu. Bind its policy at
// final link time so the menu can be hashed before the core is compiled.
#ifndef GROVE_ADAPTER
std::span<const Pin> approved_images() noexcept;
#endif
// Keep the verified file open without write/delete sharing through LoadLibrary.
// Accept only the direct children pinned relative to the host EXE.
class CheckedImage {
    HANDLE file_ = INVALID_HANDLE_VALUE;
    bool ok_ = false;
    bool validate(const std::filesystem::path& path) {
#ifdef GROVE_ADAPTER
        static constexpr Pin images[] = {
#include "grove_core.inc"
        };
#else
        const auto images = approved_images();
#endif
        std::vector<wchar_t> buf(32768);
        const auto length = static_cast<DWORD>(buf.size());
        const auto n = GetModuleFileNameW(nullptr, buf.data(), length);
        if (!n || n >= length || !path.is_absolute()) return false;
        const auto root = std::filesystem::path(buf.data()).parent_path();
        std::string_view approved;
        for (const auto& pin : images) {
            const auto direct = (root / std::filesystem::path(pin.name)).make_preferred();
            if (_wcsicmp(direct.c_str(), path.c_str()) == 0) {
                approved = pin.sha;
                break;
            }
        }
        if (approved.empty()) return false;
        const auto dir = GetFileAttributesW(path.parent_path().c_str());
        if (dir == INVALID_FILE_ATTRIBUTES || (dir & FILE_ATTRIBUTE_REPARSE_POINT)) return false;
        file_ = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                            FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_SEQUENTIAL_SCAN, nullptr);
        if (file_ == INVALID_HANDLE_VALUE) return false;
        BY_HANDLE_FILE_INFORMATION info{};
        if (!GetFileInformationByHandle(file_, &info) || info.nNumberOfLinks != 1 ||
            (info.dwFileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY))) return false;
        const auto size = GetFinalPathNameByHandleW(file_, buf.data(), length, FILE_NAME_NORMALIZED | VOLUME_NAME_DOS);
        if (!size || size >= length || _wcsicmp(buf.data(), (L"\\\\?\\" + path.native()).c_str())) return false;
        std::array<unsigned char, 16384> block{};
        Sha256 hash;
        DWORD got = 0;
        for (;;) {
            if (!ReadFile(file_, block.data(), static_cast<DWORD>(block.size()), &got, nullptr)) return false;
            if (!got) return hash.matches(approved);
            if (!hash.update(block.data(), got)) return false;
        }
    }
public:
    explicit CheckedImage(const std::filesystem::path& path) noexcept {
        try { ok_ = validate(path); } catch (...) { ok_ = false; }
    }
    CheckedImage(const CheckedImage&) = delete;
    CheckedImage& operator=(const CheckedImage&) = delete;
    ~CheckedImage() { if (file_ != INVALID_HANDLE_VALUE) CloseHandle(file_); }
    explicit operator bool() const noexcept { return ok_; }
};
#endif
} // namespace grove
