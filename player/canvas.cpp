// Exercise the production CPU-side allocation and update path without a game,
// display, sound or GPU. Blank buffers, using only the mod's declared dimensions.
#include <vise/dx12_imgui_overlay.hpp>
#include <algorithm>
#include <array>
#include <cstdio>
#include <memory>
#include <vector>
using Overlay = vise::core::Dx12ImGuiOverlay;

static int scenario(bool phone) {
    auto host = std::make_unique<Overlay>();
    // 0.14.9 sheets, with the Goods sheet padded all the way to 1024 rows.
    // Royal, the last allocation here, is only requested on phone launch.
    constexpr unsigned heights[] = {576,680,672,144,756,1016,884,1016,937,1024,1020,253,
                                    1016,1016,1024,927,1016,904,1024};
    std::vector<unsigned char> data(1024U * 1024U * 4);
    std::vector<uint32_t> ids;
    auto upload = [&](unsigned w, unsigned h) {
        const auto id = host->create_canvas(w,h);
        if (!id) return false;
        ids.push_back(id);
        const auto len = static_cast<size_t>(w)*h*4;
        return host->update_canvas(id, data.data(), len, w*4) &&
               !host->update_canvas(id, data.data(), len-1, w*4);
    };
    const auto count = std::size(heights) - (phone ? 0U : 1U);
    size_t sheets = 0;
    for (size_t i=0;i<count;++i) sheets += upload(1024,heights[i]);
    const bool main = upload(1024,576);
    const bool extra = upload(512,512);
    std::printf("%s sheets=%zu/%zu scene=%s detail=%s\n", phone?"phone":"keyboard",sheets,count,
                main?"ready":"denied",extra?"ready":"denied");
    if (!main || !extra || sheets != count) return 1;
    if (phone && host->create_canvas(1,1)) return 2;
    for (const auto id : ids) host->destroy_canvas(id);
    if (!upload(1024,576)) return 3;
    return 0;
}

int main() {
    const int phone = scenario(true);
    const int keyboard = scenario(false);
    if (phone || keyboard) return 1;
    auto host = std::make_unique<Overlay>();
    if (host->create_canvas(1025,1) || host->create_canvas(0,1024)) return 4;
    for (size_t i=0;i<17;++i) if (!host->create_canvas(1024,1024)) return 5;
    if (host->create_canvas(1,1)) return 6;
    std::puts("PASS limits on slot count, pixel budget, dimensions, byte lengths and reuse");
    return 0;
}
