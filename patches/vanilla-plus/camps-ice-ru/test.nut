dofile(getenv("STDLIB_DIR") + "load.nut", true);
dofile(getenv("ROSETTA_DIR") + "load.nut", true);
local camps = getenv("CAMPS_DIR");
local patch = getenv("CAMPS_FIX");
local checks = 0;
local function same(a, b) {
    if (!::std.Util.deepEq(a, b)) throw "Expected " + ::std.Debug.pp(b) + ", got " + ::std.Debug.pp(a);
    checks++;
}

::CampsAndArtifacts <- {ID = "mod_camps_and_artifacts", Version = "3.6.1"};
dofile(camps + "/camps_and_artifacts/rosetta_ru.nut", true);
::Rosetta.activate("ru");
local itemText = "Freezes target on hit";
local skillText = "Will freeze a target on hit";
local desc = "A successful hit will freeze the target.";
local oldShort = "Замораживает цель при попадании";
local oldLong = "Успешное попадание заморозит цель.";
local shortText = "При попадании охлаждает цель";
local longText = "При попадании цель получает эффект охлаждения.";
same(::Rosetta.translate(itemText), oldShort);
same(::Rosetta.translate(skillText), oldShort);
same(::Rosetta.translate(desc), oldLong);

local hooks = {};
local function register(id, version, title) {
    same(id, "mod_bbru_camps_ice_ru");
    same(version, "1.0.0");
}
::mods_registerMod <- register;
::mods_queue <- function (id, expr, cb) {
    same(expr, ">mod_camps_and_artifacts");
    cb();
};
::mods_hookExactClass <- function (path, callback) { hooks[path] <- callback; };
local rosetta = ::Rosetta;
delete getroottable().Rosetta;
dofile(patch, true);
same(hooks.len(), 0);
::Rosetta <- rosetta;
local knownCamps = ::CampsAndArtifacts;
delete getroottable().CampsAndArtifacts;
dofile(patch, true);
same(hooks.len(), 0);
::CampsAndArtifacts <- knownCamps;
knownCamps.Version = "3.6.2";
dofile(patch, true);
same(hooks.len(), 0);
knownCamps.Version = "3.6.1";
dofile(patch, true);
same(hooks.len(), 2);

::Const.SkillOrder <- {VeryLast = 9999};
::Const.SkillType.Special <- 16384;
local parentGetter = function () { return this.m.Description; };
::inherit <- function(path, child) {
    if (path == "scripts/skills/skill") child.skill <- {getDescription = parentGetter};
    return child;
};
dofile(camps + "/scripts/items/ammo/artifact_ammo.nut", true);
dofile(camps + "/scripts/skills/special/campart_ice_ammo.nut", true);
local ammo = ::artifact_ammo;
local skill = ::campart_ice_ammo;
ammo.m.campart_Effect = "ice";
ammo.m.Name <- "Arrows";
ammo.m.Description <- "Arrows";
ammo.m.Ammo <- 4;
ammo.Const <- ::Const;
ammo.getIconLarge <- @() null;
ammo.getIcon <- @() "arrow.png";
ammo.getValueString <- @() "value";
skill.Const <- ::Const;
foreach (key in ["ID", "Name", "Description", "Icon", "Type", "Order", "IsActive", "IsStacking", "IsHidden"]) skill.m[key] <- null;
skill.create();
skill.m.Item <- {appliesTo = @(attack) attack};
local function query(attack) {
    local rows = [{id = 10, text = oldShort}];
    skill.onQueryTooltip(attack, rows);
    same(rows[0].text, oldShort);
    return rows;
}

same(ammo.getTooltip().top().text, itemText);
same(query(true).top().text, skillText);
same(skill.m.Description, desc);
hooks["items/ammo/artifact_ammo"](ammo);
hooks["skills/special/campart_ice_ammo"](skill);
same(ammo.getTooltip().top().text, shortText);
same(query(true).top().text, shortText);
same(query(false).len(), 1);
same(skill.getDescription(), longText);
same(skill.skill.getDescription.call(skill), desc);
same(::Rosetta.translate(itemText), oldShort); // Other mods' literal matches stay intact.

local ice = ::CampsAndArtifacts.AmmoEffects.ice;
ice.Tooltip = oldShort;
same(ammo.getTooltip().top().text, shortText);
ice.Tooltip = "Custom tooltip";
same(ammo.getTooltip().top().text, "Custom tooltip");
ice.Tooltip = itemText;
skill.m.Description = oldLong;
same(skill.getDescription(), longText);
skill.m.Description = "Custom description";
same(skill.getDescription(), "Custom description");
skill.m.Description = desc;
ammo.m.campart_Effect = "fire";
same(ammo.getTooltip().top().text, "Sets target tile on fire");
ammo.m.campart_Effect = "ice";
::Rosetta.activate(null);
same(ammo.getTooltip().top().text, itemText);
same(query(true).top().text, skillText);
same(skill.getDescription(), desc);
::Rosetta.activate("ru");
same(skill.getDescription(), longText);

local applied = [];
local target = {
    isAlive = @() true
    isHiddenToPlayer = @() true
    getSkills = @() {add = @(fx) applied.push(fx.Script)}
};
skill.onTargetHit(true, target, 0, 0, 0);
same(applied, ["scripts/skills/effects/chilled_effect"]);
skill.onTargetHit(false, target, 0, 0, 0);
target.isAlive = @() false;
skill.onTargetHit(true, target, 0, 0, 0);
same(applied, ["scripts/skills/effects/chilled_effect"]);
print(format("PASS %d checks\n", checks));
