"""Deterministic, Windows-only player overlay for the tree verified by Build.ps1."""
from pathlib import Path
import json, re, sys
from prepare import ROOT, LOCAL, EVIDENCE, digest
from compare import BINS, fingerprint

SRC = LOCAL/"source"
OUT = LOCAL/"player-src"
BUILD = LOCAL/"player"
POLICY = ROOT/"player-pins.json"
if not POLICY.exists(): POLICY = ROOT/"examples/policy.json"
NAMES = tuple(BINS)[:8]
def output(name):
    return BUILD/BINS[name]/name
def location(name):
    return ("plugins/" if name.endswith(".asi") else "")+name

def parse_policy(data):
    """Reject ambiguous paths and prevent overrides of built-in module pins."""
    def pairs(items):
        seen = {location(n).casefold() for n in NAMES}
        result = {}
        for key, value in items:
            if (not re.fullmatch(r"(?:scripts/(?:lib/)?[\w.-]+\.luau|plugins/[\w.-]+\.asi)", key, re.ASCII)
                    or ".." in key or key.casefold() in seen or Path(key).is_reserved()
                    or not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value)):
                raise ValueError("Invalid or duplicate policy entry: " + key)
            seen.add(key.casefold())
            result[key] = value
        return result
    entries = json.loads(data, object_pairs_hook=pairs)
    if not isinstance(entries, dict) or not any(k.startswith("scripts/") for k in entries):
        raise ValueError("Include at least one script")
    return entries

MODS = parse_policy(POLICY.read_bytes())

def save(path, data):
    if isinstance(data, str):
        data = data.encode()
    if not path.is_relative_to(ROOT) or any(p.is_symlink() or p.is_junction() for p in (path,*path.parents) if p.is_relative_to(ROOT)):
        raise RuntimeError(str(path))
    path.parent.mkdir(exist_ok=True,parents=True)
    if path.exists():
        if path.stat().st_nlink!=1: raise RuntimeError("Linked output: "+str(path))
        if path.read_bytes()==data: return
    path.write_bytes(data)

def table(name,pins):
    if not pins: raise ValueError("Empty allowlist")
    for k,v in pins.items():
        if not re.fullmatch(r"@?[a-zA-Z0-9_./-]+",k) or ".." in k or not re.fullmatch("[0-9a-f]{64}",v):
            raise ValueError(k)
    save(OUT/("grove_"+name+".inc"),"".join('    {"'+k+'", "'+v+'"},\n' for k,v in sorted(pins.items())))

# Original line numbers are stable because prepare.py verifies the complete
# upstream Git tree. Also verify the anchor of every single replacement.
def edit(data, changes):
    lines = data.decode().splitlines(keepends=True)
    prev=len(lines)+1
    for start,end,anchor,replacement in sorted(changes,reverse=True):
        if end>=prev or anchor not in lines[start-1]: raise ValueError((start,anchor,lines[start-1]))
        lines[start-1:end] = [replacement+"\n"] if replacement else []
        prev=start
    return "".join(lines).encode()

settings = '''            config.dev_bridge_enabled = false;
            config.dev_bridge_token.clear();
            config.enable_plugin_watch = false;
            config.update_reminder = false;
            config.plugins_dir = "plugins";
            config.scripts_dir = "scripts";
            trace_config = {};'''

changes={
"CMakeLists.txt":[(3,3,"project(VISE",'''project(VISE VERSION 0.1.0 LANGUAGES C CXX)
if(NOT MSVC OR NOT WIN32)
    message(FATAL_ERROR "Grove requires MSVC on Windows")
endif()
add_compile_options("$<$<COMPILE_LANGUAGE:C,CXX>:/guard:cf>")
add_link_options(/guard:cf /DYNAMICBASE /HIGHENTROPYVA /NXCOMPAT /Brepro)
include_directories("${CMAKE_CURRENT_SOURCE_DIR}")
add_executable(grove_check grove_check.cpp)
target_compile_features(grove_check PRIVATE cxx_std_20)''')],
"core/CMakeLists.txt":[(6,6,"dev_bridge.cpp",""),(97,97,"ws2_32","    target_link_libraries(vise_offline_core PUBLIC windowscodecs ole32 gdi32)"),(193,193,"winhttp","")],
"core/include/vise/core_config.hpp":[(87,87,"update_reminder","    bool update_reminder = false;")],
"core/include/vise/mod_package.hpp":[(1389,1483,"inline PackageScan scan_packages","inline PackageScan scan_packages(const std::filesystem::path&) { return {}; }")],
"core/include/vise/offline_module.hpp":[
    (27,27,"class OfflineModule",'''#include "grove_gate.hpp"
class OfflineModule {'''),
    (46,46,"#ifdef _WIN32",'''#ifdef _WIN32
        grove::CheckedImage approved(load_path);
        if (shadow || !approved) {
            error_code_ = ERROR_ACCESS_DENIED;
            error_message_ = "Grove rejected an unapproved native module";
            return;
        }''')],
"core/src/core_dll.cpp":[
    (9,9,"vise/dev_bridge.hpp",'#include "grove_gate.hpp"'),
    (106,106,"winhttp.h",""),
    (6657,6657,"LoadLibraryExW",'''        grove::CheckedImage approved(path);
        if (!approved) continue;
        const HMODULE module = LoadLibraryExW(path.c_str(), nullptr,
            LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_APPLICATION_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);'''),
    (7992,8313,"One GitHub",'''vise_status_t set_update_reminder_native(void*, vise::core::NativeCallContext& ctx) noexcept
{
    (void)ctx.set_return_i32(0);
    return VISE_OK;
}'''),
    (8454,8454,"apply_dev_bridge",settings),(8464,8464,"apply_dev_bridge",settings),
    (8487,8487,"update_reminder_state",'''        vise::core::update_reminder_state().set_enabled(false);
        log(VISE_LOG_INFO, "Grove player 1.1.0 | SHA-256 policy active | developer services and updates off");'''),
    (8810,8992,"UpdateCheckGuard",""),
    (11593,11594,"v.update_reminder",""),
    (11630,11637,"v.update_reminder","                            self.cached.update_reminder = false;"),
    (12731,12761,"Stop DevBridge",""),(12895,12900,"dev_bridge.running",""),
    (13301,13308,"vise_core_reload_plugin","VISE_CORE_API int VISE_CALL vise_core_reload_plugin(const char*) { return 0; }")],
"adapters/xinput1_4/proxy.cpp":[
    (17,17,'orig_chain.hpp','''#include "orig_chain.hpp"
#define GROVE_ADAPTER 1
#include "grove_gate.hpp"'''),
    (234,474,"refuse_vise_orig",'''BOOL CALLBACK init_real_xinput(PINIT_ONCE, PVOID, PVOID*) noexcept
{
    load_system32_xinput();
    return TRUE;
}'''),
    (729,729,"LoadLibraryExW",'''    grove::CheckedImage approved(core_dll_path);
    if (!approved) return;
    HMODULE core_mod = LoadLibraryExW(''')],
"core/include/vise/overlay_asset_validation.hpp":[(29,29,"kMaxLiveCanvases = 16u",'''// 19 artwork sheets, scene and detail. The separate pixel budget keeps
// the live RGBA staging limit at 68 MiB even when 21 slots are in use.
inline constexpr std::size_t kMaxLiveCanvases = 21u;
inline constexpr uint64_t kMaxTotalLivePixels = 17ull * 1024ull * 1024ull;''')],
"core/src/dx12_imgui_overlay.cpp":[(2090,2419,"capture_backbuffer",'''Dx12ScreenshotResult Dx12ImGuiOverlay::capture_backbuffer(uint32_t) noexcept { return {}; }
void Dx12ImGuiOverlay::process_pending_screenshot() noexcept {}'''),
    (2835,2840,"const auto live =",'''    std::size_t live = 0;
    uint64_t pixels = static_cast<uint64_t>(width) * height;
    for (const auto& item : canvases_) {
        if (item.compat_layer || item.static_atlas) continue;
        ++live;
        pixels += static_cast<uint64_t>(item.width) * item.height;
    }
    if (live >= kMaxLiveCanvases || pixels > kMaxTotalLivePixels)
        return 0u;''')],
"plugins/vise-menu/src/menu_control_pipe.cpp":[(145,145,"#ifdef _WIN32","#if 0 // no pipe server"),(449,449,"bool build_local_user_pipe_sd",'''#endif
#if 0 // no security descriptor creation or named pipe
bool build_local_user_pipe_sd(LocalPipeSecurityDescriptor& out,''')],
"plugins/vise-menu/src/menu_settings.hpp":[(1490,1490,"control_pipe_enabled","                parsed.ui.control_pipe_enabled = false;")],
"plugins/vise-menu/src/trainer.cpp":[(9859,9890,"MenuSettings cfg",""),(20593,20600,'section("UPDATES")',"")],
"plugins/luau/src/plugin.cpp":[
    (1,1,"vise.hpp",'''#include <vise.hpp>
#define GROVE_SCRIPT 1
#include "grove_gate.hpp"'''),
    (3465,3465,"{",'''{
    if (!chunk || !grove::script_allowed(chunk, source)) {
        host_.log(VISE_LOG_ERROR, std::string("Luau reload rejected by Grove policy: ") + (chunk ? chunk : "?"));
        return false;
    }'''),
    (3515,3515,"loading_ = false",'''    loading_ = false;
    host_.log(VISE_LOG_INFO, std::string("Grove initialized ") + chunk);'''),
    (3550,3685,"bool Script::dev_eval",'''bool Script::dev_eval(std::string_view, std::string& out, std::vector<std::string>& prints, std::string& error)
{
    out = "null";
    prints.clear();
    error = "Evaluation disabled in Grove";
    return false;
}'''),
    (3836,3837,"native_interface_call",""),
    (4134,4137,"memory_read",'''    if (script(vm).identity_ == "@viral.luau") {
        lua_pushcfunction(vm, memory_read, "vise.memory.read");
        lua_setfield(vm, -2, "read");
    }'''),
    (7317,7319,"max_memory_read_bytes",'''    if (script(vm).identity_ != "@viral.luau" || !(size >= 8.0 && size <= 1024.0) ||
        std::fmod(size, 8.0) != 0.0) {
        luaL_argerror(vm, 2, "Grove restricts Viral to bounded game arrays");'''),
    (11404,11404,"same file under",'''    if (!grove::script_allowed(chunk_name, source) ||
        (self.identity_ == "@viral.luau" && !chunk_name.starts_with("@lib/viral_")) ||
        (self.identity_ != "@viral.luau" && chunk_name.starts_with("@lib/viral_"))) {
        luaL_errorL(vm, "Grove rejected an unapproved library: %s", module_key.c_str());
    }'''),
    (19614,19686,"VISE_LUAU_DEV_EVAL",'''VISE_LUAU_DEV_EVAL(const char*, size_t, uint32_t, char*, size_t, size_t*)
{
    return VISE_ERR_UNAVAILABLE;
}'''),
    (19711,19774,"VISE_LUAU_DEV_RELOAD",'''VISE_LUAU_DEV_RELOAD(char*, size_t, size_t*)
{
    return VISE_ERR_UNAVAILABLE;
}''')],
# A separate C++ smoke driver dispatches the retail DLL. It never injects
# test scripts or gives test libraries a slot in the player allowlist.
"hosts/mod-test/main.cpp":[
    (1822,1825,"!write_text",""),
    (1919,1957,"contains_ci",'''    if (elapsed < o.seconds) fail_file("dispatch stopped early");
    for (const auto& e : game.script_errors) fail_file(e);
    const auto loaded = std::count_if(game.logs.begin(), game.logs.end(), [](const auto& m) {
        return m.starts_with("Grove initialized @");
    });
    if (!loaded) fail_file("no scripts initialized");
    if (game.script_errors.empty() && loaded && elapsed >= o.seconds) ++outcome.passed;
    return finish_outcome();
}''')]
}

def stage():
    # Reject foreign files that could affect CMake discovery or include resolution.
    added={"grove_gate.hpp","grove_check.cpp","grove_scripts.inc","grove_plugins.inc","grove_core.inc","images.cpp"}
    for f in OUT.rglob("*"):
        if f.is_symlink() or f.is_junction(): raise RuntimeError(str(f))
        rel=f.relative_to(OUT)
        if rel.as_posix() not in added and not (SRC/rel).exists(): raise RuntimeError(str(rel))
    for f in SRC.rglob("*"):
        if not f.is_file(): continue
        rel=f.relative_to(SRC)
        data=f.read_bytes()
        if rel.as_posix() in changes:
            data=edit(data,changes[rel.as_posix()])
        if rel.as_posix()=="CMakeLists.txt":
            data+=b"\nforeach(t IN ITEMS vise_core_dll grove_check vise_mod_test)\n    target_sources(${t} PRIVATE images.cpp)\nendforeach()\n"
        save(OUT/rel,data)
    save(OUT/"grove_gate.hpp",(ROOT/"player/grove_gate.hpp").read_bytes())
    save(OUT/"grove_check.cpp",(ROOT/"player/check.cpp").read_bytes())
    save(OUT/"images.cpp",(ROOT/"player/images.cpp").read_bytes())
    table("scripts",{"@"+k.removeprefix("scripts/"):v for k,v in MODS.items() if k.startswith("scripts/")})
def plugins():
    p={location(k):digest(output(k)) for k in NAMES[2:]}
    p.update({k:v for k,v in MODS.items() if k.startswith("plugins/")})
    table("plugins",p)
def core():
    table("core",{"vise_core.dll":digest(output("vise_core.dll"))})
def manifest():
    units={}
    for name in NAMES:
        f=output(name)
        old=fingerprint((LOCAL/"win64"/BINS[name]/name).read_bytes())
        cur=fingerprint(f.read_bytes())
        if old["exports"]!=cur["exports"]: raise ValueError("Export change: "+name)
        imports={**cur["imports"],**cur["delay_imports"]}
        if not cur["cfg"] or any(re.match(r"(ws2_32|winhttp|wininet|urlmon)\.",lib,re.I) or any("CreateNamedPipe" in fn for fn in symbols) for lib,symbols in imports.items()):
            raise ValueError("Unexpected imports or missing CFG in "+name)
        units[location(name)]={"sha256":digest(f),"exports":len(cur["exports"]),"imports":sorted(imports),"cfg":cur["cfg"]}
    save(EVIDENCE/"player.json",json.dumps({"name":"Grove","compatibility":"1.1.0","units":units,"policy":digest(POLICY),
         "tools":{f:digest(BUILD/f) for f in ["grove_check.exe","hosts/mod-test/vise-mod-test.exe"]}},indent=2)+"\n")
    print("Grove player: eight modules, all exports matched, CFG enabled")
if __name__=="__main__":
    dict(stage=stage,plugins=plugins,core=core,manifest=manifest)[sys.argv[1]]()
