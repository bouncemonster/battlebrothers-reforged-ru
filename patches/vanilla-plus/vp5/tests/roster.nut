local sourceFile = vargv[0];
local protected = vargv[1] == "protected";
local paladinFile = vargv[2];
local treasureFile = vargv[3];
::inherit <- function(path, value) { return value; };
dofile(sourceFile);
dofile(paladinFile);
dofile(treasureFile);
local checks = 0;
function ck(value, message) { if (!value) throw "CHECK_FAILED " + message; ++checks; }
function actor(id, player) {
    return {getID = function() { return id; }, getFlags = function() { return {get = function(key) { return key == "IsPlayerCharacter" ? player : null; }}; }};
}
function roster(items) {
    return {items = items, adds = 0, removes = 0,
        add = function(bro) { ++this.adds; this.items.push(bro); },
        remove = function(bro) { ++this.removes; this.items.remove(this.items.find(bro)); },
        getAll = function() { return this.items; }
    };
}
local P = "roster.player", S = "roster.stronghold";
function scenario(playerList, baseList) {
    local playerRoster = roster(playerList), baseRoster = roster(baseList);
    local object = {
        MoveAtoB = ::stronghold_screen_roster_module.MoveAtoB,
        getRosterWithTag = function(tag) { return tag == P ? playerRoster : baseRoster; },
        getBroWithTagAndID = function(id, tag) {
            foreach (bro in this.getRosterWithTag(tag).getAll()) if (bro.getID() == id) return bro;
            return null;
        }
    };
    return {object = object, player = playerRoster, town = baseRoster};
}
function move(s, id, from, to) { s.object.MoveAtoB({ID = id, OriginTag = from, DestinationTag = to, Position = 0}); }
function canContinue(origin, playerRoster) {
    origin.World <- {getPlayerRoster = function() { return playerRoster; }};
    return origin.onCombatFinished();
}
local hero = actor(100, true), ordinary = actor(200, false), other = actor(300, false);

local direct = scenario([hero, other], [ordinary]);
ck(canContinue(::paladin_commander_scenario, direct.player), "paladin initially has hero");
ck(canContinue(::treasure_hunters_scenario, direct.player), "treasure hunters initially has last hero");
move(direct, 100, P, S);
ck((direct.player.items.find(hero) != null) == protected, "outgoing player character protection");
ck((direct.town.items.find(hero) == null) == protected, "base does not receive protected hero");
ck(direct.player.removes == (protected ? 0 : 1), "player remove count");
ck(direct.town.adds == (protected ? 0 : 1), "base add count");
ck(canContinue(::paladin_commander_scenario, direct.player) == protected, "exact paladin onCombatFinished");
ck(canContinue(::treasure_hunters_scenario, direct.player) == protected, "exact treasure onCombatFinished");

local normal = scenario([hero, other], [ordinary]);
move(normal, 300, P, S);
ck(normal.player.items.len() == 1 && normal.player.items[0] == hero, "ordinary departure");
ck(normal.town.items.len() == 2 && normal.town.items[1] == other, "ordinary arrival");
move(normal, 200, S, P);
ck(normal.player.items.len() == 2 && normal.player.items[1] == ordinary, "ordinary return");
ck(normal.town.items.len() == 1 && normal.town.items[0] == other, "ordinary source removal");
ck(canContinue(::paladin_commander_scenario, normal.player), "normal moves preserve paladin");
ck(canContinue(::treasure_hunters_scenario, normal.player), "normal moves preserve hunters");

local recovery = scenario([other], [hero]);
move(recovery, 100, S, P);
ck(recovery.player.items.find(hero) != null && recovery.town.items.len() == 0, "allow restoring an already stored player character");
ck(recovery.player.adds == 1 && recovery.town.removes == 1, "recovery exactly once");
ck(canContinue(::paladin_commander_scenario, recovery.player), "paladin recovery");
ck(canContinue(::treasure_hunters_scenario, recovery.player), "hunters recovery");

print((protected ? "BACKEND_GUARD_PASS " : "BACKEND_ORIGIN_FAILURE_REPRODUCED ") + checks + " checks; exact MoveAtoB and two XBE onCombatFinished consumers; mocked rosters; no game\n");
