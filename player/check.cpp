// Standalone test for the same file guard linked into the native loader.
#include "grove_gate.hpp"
#include <cstdio>

int wmain(int argc, wchar_t** argv) {
    if (argc != 2) return 2;
    const std::filesystem::path image(argv[1]);
    grove::CheckedImage checked(image);
    if (!checked) {
        std::puts("denied");
        return 1;
    }
    // Request write permission without modifying the file.
    HANDLE h = CreateFileW(image.c_str(), GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE,
                           nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h != INVALID_HANDLE_VALUE) { CloseHandle(h); return 3; }
    if (GetLastError() != ERROR_SHARING_VIOLATION) return 4;
    std::puts("approved and locked");
    return 0;
}
