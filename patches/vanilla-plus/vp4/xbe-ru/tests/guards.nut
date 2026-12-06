// Only loader boundaries are synthetic here; the paired test uses real Rosetta.
::callback <- null;
::mods_registerMod <- function(id, version, name) {};
::mods_queue <- function(id, dependencies, fn) { ::callback = fn; };
::logWarning <- function(message) {};
::logInfo <- function(message) {};
::include <- function(path) { throw "Dependency guard attempted to read private data"; };
dofile(vargv[0]);
local function skipped(label) {
    if (::BBRUXbeRU.install() != false || ::BBRUXbeRU.Ready || ::BBRUXbeRU.Pairs != null)
        throw "Guard failed: " + label;
    print("PASS " + label + "\n");
}
skipped("missing XBE");
::XBE <- {Version = 0.9};
skipped("missing Rosetta");
::Rosetta <- {Version = "0.5.0", langs = {ru = {}}, maps = {}};
::XBE.Version = 1.0;
skipped("unsupported XBE version");
::XBE.Version = 0.9;
::Rosetta.Version = "0.6.0";
skipped("unsupported Rosetta version");
delete ::Rosetta.Version;
skipped("incomplete Rosetta API");
::Rosetta.Version <- "0.5.0";
delete ::Rosetta.langs.ru;
skipped("missing Russian language registration");
print("SUITE PASS guards\n");
