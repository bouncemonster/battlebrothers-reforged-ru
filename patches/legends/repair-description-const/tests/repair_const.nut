// Isolated Squirrel VM regression: load the complete author adapter unchanged.
// Hooks are a minimal registration fixture; this is not the native game.
if (vargv.len() != 2) throw "Expected adapter and extracted core description paths";

::Const <- { UI = { Color = { PositiveEventValue = "#12AB34" } } };
::BBRULegends <- { Enabled = true };
local hooks = {};
local mod = {
    hook = function(path, install)
    {
        local q = { getTitle = null, getDescription = null,
                    getModifierToolip = null, getUpdateText = null };
        install(q);
        hooks[path] <- q;
    }
};

local stockFunction = dofile(vargv[1]);
local stock = stockFunction.call(::getroottable());
if (stock.len() != 725 + 2 * ::Const.UI.Color.PositiveEventValue.len())
    throw "Pinned stock description does not match the adapter guard";
dofile(vargv[0]);
::BBRULegends.installEquipmentWork(mod);
local repairPath = "scripts/entity/world/camp/buildings/repair_building";
local workshopPath = "scripts/entity/world/camp/buildings/workshop_building";
if (hooks.len() != 2 || !(repairPath in hooks) || !(workshopPath in hooks))
    throw "Unexpected hook registration";
local q = hooks[repairPath];
local building = {};
if ("Const" in building) throw "Fixture must have no building.Const";
local unknown = { untouched = true };
local cases = [
    { name = "enabled_stock_root_const", enabled = true, input = stock, translate = true },
    { name = "enabled_unknown_string", enabled = true, input = "Third-party repair description", translate = false },
    { name = "enabled_unknown_object", enabled = true, input = unknown, translate = false },
    { name = "disabled_stock_no_root_const", enabled = false, input = stock, translate = false }
];
local passed = 0, failed = 0;
foreach (test in cases)
{
    ::BBRULegends.Enabled = test.enabled;
    if (!test.enabled) delete ::Const;
    local originalCalls = 0;
    local original = function() { originalCalls++; return test.input; };
    local wrapped = q.getDescription(original);
    local error = null;
    try
    {
        local actual = wrapped.call(building);
        if (originalCalls != 1) throw "Original getDescription call count changed";
        if ("Const" in building) throw "Adapter mutated the building";
        if (test.translate)
        {
            if (typeof actual != "string" || actual == stock ||
                actual.find("Палатка чинит снаряжение в запасе и на бойцах.") != 0 ||
                actual.find("[color=#12AB34]33%[/color]") == null)
                throw "Expected repair translation using root color";
        }
        else if (actual != test.input) throw "Unknown or disabled description changed";
    }
    catch (exception) { error = exception.tostring(); }
    if (error == null)
    {
        passed++;
        print("CASE|" + test.name + "|PASS|original_calls=" + originalCalls + "\n");
    }
    else
    {
        failed++;
        print("CASE|" + test.name + "|FAIL|" + error + "\n");
    }
}
print("LEGENDS028_REPAIR_CONST passed=" + passed + " failed=" + failed + "\n");
