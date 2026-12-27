#include "grove_gate.hpp"

std::span<const grove::Pin> grove::approved_images() noexcept {
    static constexpr Pin images[] = {
#include "grove_plugins.inc"
    };
    return images;
}
