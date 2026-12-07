::mode <- vargv[0];
dofile("checks_vp4.nut");
dofile("checks_curse.nut");
dofile("checks_xbe.nut");
::included <- {};
::warnings <- [];
::index <- dofile("index.nut");
::errors <- [];
::quitRequested <- false;
::infoMessages <- [];
::logInfo <- function(text) {::infoMessages.push(text); print("INFO " + text + "\n");};
::logWarning <- function(text) {::warnings.push(text); print("WARN " + text +"\n");};
::logError <- function(text) {::errors.push(text); print("ERROR " + text + "\n");};
::Time <- {getRealTimeF = @() 12.0, clearEvents=@() null};
::GameInfo <- {getVersionNumber = @() "1.5.2.3"};
::String <- {replace = @(str, old, val) str.find(old) == null ? str : str.slice(0, str.find(old)) + val + str.slice(str.find(old)+old.len())};
::Math <- {min=@(a,b) a<b?a:b, max=@(a,b) a>b?a:b,minf=@(a,b) a<b?a:b, maxf=@(a,b) a>b?a:b,
    rand=@(a,b) b, floor=floor, pow=pow, round=@(x) floor(x+0.5)};
::Const <- {DLC={Lindwurm=true,Unhold=true,Wildmen=true,Desert=true,Paladins=true},
    Items={ItemType={None=0,Legendary=1,Named=2,Tool=4,Crafting=8,TradeGood=16}, ItemFilter={All=31}},
    Strings={EntityName=["Некромант"]}, FactionTrait={Actions=[[],[]],NobleHouse=0,OrientalCityState=1},
    World={Spawn={Troops={}},LocationType={Unique=1}}, Perks={findById=@(id) null},
    UI={Color={PositiveValue="green",NegativeValue="red"}}, Attributes={COUNT=8}, SkillType={Trait=1,PermanentInjury=2}};
foreach (key in ["CharacterBackgrounds","CharacterLaborerBackgrounds","CharacterVillageBackgrounds","CharacterThiefBackgrounds","CharacterPiracyBackgrounds","CharacterVeteranBackgrounds"]) ::Const[key] <- [];
foreach (name in dofile("troops.nut")) ::Const.World.Spawn.Troops[name] <- {Cost=10};
// Only vanilla perk anchors consumed by Hackflow's config are required in this fixture.
::Const.Perks.LookupMap <- {};
::Const.Perks.Perks <- [[],[],[],[],[],[],[]];
foreach(pair in [[4,"overwhelm"],[5,"berserk"],[6,"killing_frenzy"],[2,"taunt"],[5,"nimble"]]) {
    local id="perk."+pair[1];
    local perk={ID=id,Name=pair[1],Tooltip=pair[1]};
    ::Const.Perks.LookupMap[id] <- perk;
    ::Const.Perks.Perks[pair[0]].push(perk);
}
::Const.Perks.findById = function(id){return id in this.LookupMap?this.LookupMap[id]:null;};
::Const.UI.getColorized <- @(text,color) "[color="+color+"]"+text+"[/color]";
::Const.MoodState <- {Disgruntled=1};
::Const.MoodStateName <- ["Angry","Disgruntled","Dissatisfied","Neutral","Content","Eager","Euphoric"];
::Const.FactionType <- {COUNT=10,Player=0,Goblins=1,Barbarians=2,OrientalBandits=3,Orcs=4,Zombies=5,NobleHouse=6,OrientalCityState=7};
::Const.Faction <- {COUNT=10}; ::Const.FactionAlliance <- []; ::Const.FactionBase <- [];
::Const.World.FootprintsType <- {Goblins=1,Barbarians=2,Nomads=3,Orcs=4,Undead=5,Nobles=6,CityState=7};
foreach (n in ["GoblinRaiders","Barbarians","NomadDefenders","OrcRaiders","Necromancer","Noble","Southern"]) ::Const.World.Spawn[n] <- [];
::buildTextFromTemplate <- @(text,vars) text;
::World <- {spawnEntity=@(...) null,spawnLocation=@(...) null,getPlayerEntity=@() null,getGuestRoster=@() null,
    getPlayerRoster=@() null,getTemporaryRoster=@() null,getRoster=@(id) null};
::Tactical <- {spawnEntity=@(...) null,getCasualtyRoster=@() null};
::inherit <- function(path,prototype) { return prototype; };
::new <- function(path) {
    if (path == "scripts/mods/modern_hooks/js_connection" || path == "scripts/mods/msu/popup") {
        // The installed RU adapter may pass a third argument for the localized visible message.
        return {showRawText = function(text,quit=false,displayText=null) {
            if (quit) ::quitRequested = true;
            print("DIALOG " + (displayText == null ? text : displayText) + "\n");
        }};
    }
    if (path == "scripts/mods/msu/settings_screen") return {};
    if (path == "scripts/ui/screens/stronghold/stronghold_screen") {
        ::include(path);
        return ::stronghold_screen;
    }
    throw "undeclared engine new " + path;
};
::IO <- {function enumerateFiles(prefix) {
    if (prefix.slice(-1)!="/") prefix+="/";
    return ::index.filter(@(i,p) p.find(prefix)==0);
}};
::include <- function (script) {
    if (script.len()>=4 && script.slice(-4)==".nut") script=script.slice(0,-4);
    if (script in ::included) return;
    ::included[script] <- true;
    if (script=="msu/load") {
        // Bounded MSU bootstrap: actual registry, mod, settings, tooltips and keybind services.
        // Debug, Serialization and PersistentData only register sinks; UI/engine are synthetic.
        ::MSU.System <- {}; ::MSU.SystemID <- {Registry=2,ModSettings=3,Tooltips=4,Keybinds=5};
        ::include("msu/systems/system"); ::include("msu/systems/system_mod_addon");
        ::include("msu/systems/registry/load");
        foreach (service in ["Debug","ModSettings","Keybinds","Serialization","PersistentData","Tooltips"])
            ::MSU.System[service] <- {registerMod=@(mod) null};
        ::include("msu/systems/mod"); ::include("msu/hooks/config/items");
        foreach (path in ["settings_element","elements/settings_title","settings_page","settings_panel"])
            ::include("msu/systems/mod_settings/"+path);
        ::MSU.UI <- {registerConnection=@(o) null,addOnConnectCallback=@(fn) null,JSConnection={isConnected=@() false}};
        ::include("msu/systems/mod_settings/load");
        ::include("msu/systems/tooltips/load");
        ::include("msu/systems/keybinds/load");
        return;
    }
    if (::index.find(script)==null) {
        if (script == "scripts/entity/world/settlements/buildings/building" ||
            script == "scripts/entity/world/attached_location" || script == "scripts/entity/world/settlement" ||
            script == "scripts/skills/skill" || script == "scripts/skills/backgrounds/character_background" ||
            script == "scripts/items/accessory/accessory" || script == "scripts/mods/msu/empty_bb_class") return;
        throw "undeclared include " + script;
    }
    print("READ "+script+".nut\n");
    return dofile("vfs/" + script + ".nut",false);
};
local function requireThat(condition,message) { if (!condition) throw message; print("PASS "+message+"\n"); }
local function run() {
    if (::mode.find("fix-")==0) {::runFocusedFixes(requireThat);return;}
    local modern=::mode!="no-modern", legacy=::mode!="no-legacy";
    if (legacy && modern && ::mode!="no-msu") ::include("scripts/config/!msu");
    if (legacy && modern) ::include("scripts/config/!stdlib");
    if (modern) ::include("scripts/config/modern_hooks");
    if (modern && legacy) ::include("scripts/config/z_hackflows_perks");
    if (legacy) ::include("scripts/!mods_preload/!!redirect");
    if (legacy && modern && ::mode!="no-msu") ::include("scripts/!mods_preload/!!z_msu_preload");
    if (modern) ::include("scripts/!mods_preload/!!zz_modern_hooks_patch_mod_hooks");
    if (!legacy) {
        local err=null;
        try {::include("scripts/!mods_preload/mod_backgrounds_and_events");}catch(e){err=e;}
        requireThat(::errors.len()>=1 && ::errors[0].find("requires the original mod_hooks")!=null &&
          ::quitRequested && err!=null && err.find("mods_hookExactClass")!=null &&
          !("mods_hookDescendants" in getroottable()),"Modern alone fails XBE with original loader diagnostic");
        return;
    }
    if (!modern) {
        local err=null; try {::include("scripts/!mods_preload/mod_camps_and_artifacts");} catch(e){err=e;}
        requireThat(err!=null && err.find("not using a numeric version")!=null,"Legacy alone rejects Camps semantic version");
        return;
    }
    ::include("scripts/!mods_preload/!rosetta");
    if (::mode=="stdlib-floor") {
        // Dependency-boundary fixture only: real 2.6 implementation remains loaded,
        // but the graph receives a deliberately insufficient declared version.
        ::Hooks.register("stdlib", "2.4", "Synthetic declared stdlib floor");
    } else ::include("scripts/!mods_preload/!stdlib");
    ::include("scripts/!mods_preload/mod_AC");
    ::include("scripts/!mods_preload/mod_background_perks");
    ::include("scripts/!mods_preload/mod_backgrounds_and_events");
    ::include("scripts/!mods_preload/mod_bbru_camps_ice_ru");
    ::include("scripts/!mods_preload/mod_camps_and_artifacts");
    ::include("scripts/!mods_preload/mod_hackflows_perks");
    ::include("scripts/!mods_preload/mod_modern_hooks");
    ::include("scripts/!mods_preload/mod_retinue_ups");
    ::include("scripts/!mods_preload/mod_standout_enemies");
    foreach (script in dofile("overlay_preloads.nut")) ::include(script);
    if (::mode=="no-msu") {
        local accepted = ::Hooks.__validateModCompatibility();
        local missingFor = function(id) {
            foreach(message in ::errors) {
                if(message.find(id)!=null && message.find("mod_msu")!=null) return true;
            }
            return false;
        };
        requireThat(accepted==false && ::quitRequested && !::Hooks.hasMod("mod_msu")
            && missingFor("mod_rosetta") && missingFor("mod_camps_and_artifacts"),
            "real dependency graph rejects missing MSU for Rosetta and Camps");
        return;
    }
    ::include("scripts/!mods_preload/msu");
    if (::mode=="stdlib-floor") {
        local accepted=::Hooks.__validateModCompatibility(), rejectsRetinue=false;
        foreach (message in ::errors)
            if (message.find("mod_retinue_ups")!=null && message.find("stdlib")!=null) rejectsRetinue=true;
        requireThat(!accepted && ::quitRequested && rejectsRetinue,
            "real Modern dependency graph rejects declared stdlib 2.4 for Retinue >=2.5 before queues");
        return;
    }
    requireThat(::Hooks.__validateModCompatibility(),"real Modern dependency validation");
    ::include("scripts/!mods_preload/~~finalize");
    ::include("scripts/!mods_preload/~~modern_hooks");
    ::setdebughook(null);
    requireThat(::errors.len()==0,"no errors during real author queue");
    requireThat(::Hooks.getMod("mod_stronghold").getVersionString()=="2.18.1" && ::MSU.hasMod("mod_stronghold"),
        "Stronghold 2.18.1 registers with real Modern Hooks and MSU after running its full preload");
    requireThat(::Hooks.LateJSFiles.find("ui/mods/const/bbru_stronghold_text_ru.js")!=null &&
        ::Hooks.LateJSFiles.find("ui/mods/const/stronghold_text.js")==null &&
        ::Hooks.LateJSFiles.find("ui/mods/stronghold_screen.js")!=null,
        "actual RU startup selects the Russian Stronghold table and registers its screen through Modern Hooks");
    local shQueue=null,caQueue=null;
    foreach(i,message in ::infoMessages) if(message.find("Executing queued function")!=null) {
        if(message.find("(mod_stronghold)")!=null) shQueue=i;
        if(message.find("(mod_camps_and_artifacts)")!=null) caQueue=i;
    }
    requireThat(shQueue!=null && caQueue!=null && shQueue<caQueue,
        "actual whole-set queue executes Stronghold before Camps and Artifacts");

    requireThat(::Rosetta.active=="ru" && ::Rosetta.translate("Skullrender")=="Раздроб Черепов" && ::Rosetta.translate("Along the Way...")=="В пути...","Camps and XBE in actual Russian Rosetta");
    requireThat(::Const.Items.Artifacts.len()>40 && ::Const.Items.ItemType.Artifact==1 && ::MSU.hasMod("mod_camps_and_artifacts"),"Camps registers artifacts and MSU registry");
    requireThat(::Hooks.getMod("mod_background_perks").getVersionString()=="2.6.2"
        && ::Hooks.getMod("mod_hackflows_perks").getVersionString()=="1.6.3"
        && ::MSU.hasMod("mod_background_perks") && ::MSU.hasMod("mod_hackflows_perks"),"both companion mods registered with actual Modern Hooks and MSU");
    local perks={
        balance="Равновесие", battle_flow="Боевой поток", full_force="Всем весом",bloody_harvest="Кровавая жатва",
        stabilized="Стабилизация",flesh_on_the_bones="Мясо на костях"};
    local tips={balance="Теряет только",battle_flow="Первое убийство за ход",full_force="Вкладывайте весь вес",bloody_harvest="Получите",
        stabilized="Специализация на средней броне",flesh_on_the_bones="Кости есть"};
    local taggedChances={}, basePerks={}, xbePerks={};
    foreach(bg,chances in ::BgPerks.chances) {
        local xbe=bg.find("hackflows_")==0;
        if(xbe) taggedChances[bg] <- true;
        foreach(id,value in chances) {
            if(value>0 && id.find("hackflows.")==0) (xbe ? xbePerks : basePerks)[id.slice(10)] <- true;
        }
    }
    requireThat(taggedChances.len()==36 && ::BgPerks.chances.hackflows_berserker["hackflows.battle_flow"]==20
        && ::BgPerks.chances.hackflows_paladin_commander==::BgPerks.chances.paladin,
        "XBE registered all 36 background chance tables after Starting Perks");
    foreach(key,expectedName in perks) {
        requireThat(key in basePerks && key in xbePerks,"vanilla and XBE actual chance tables include "+key);
        local id="perk.hackflows."+key;
        local definition=::Const.Perks.LookupMap[id];
        local originalTooltip=definition.Tooltip;
        local perk=::Const.Perks.findById(id);
        requireThat(perk.Name==expectedName && perk.Tooltip!=originalTooltip && perk.Tooltip.find(tips[key])==0 &&
          ::Const.Perks.Perks[perk.Row].find(perk)!=null, "registered perk and Rosetta Russian tooltip "+key);
    }
    requireThat(!("perk.hackflows.potential" in ::Const.Perks.LookupMap),"Reforged-only perk omitted in Vanilla+");
    local player={m={PerkPoints=3, PerkPointsSpent=5},unlocks=[],baseRuns=0,getName=@() "bro",
        getDaysWounded=@() 0,getRosterTooltip=@() [], updateLevel=@() null,setAttributeLevelUpValues=@(v) null,onHired=@() null,
        onSerialize=@(out) null,onDeserialize=@(input) null,
        hasPerk=function(id){return this.unlocks.find(id)!=null;},
        unlockPerk=function(id){this.unlocks.push(id); this.m.PerkPoints--; this.m.PerkPointsSpent++; return true;},
        setStartValuesEx=function(backgrounds,addTraits=true){
            this.baseRuns++; local bg=backgrounds[0]; this.m.Background <- {getID=@() bg};
        }};
    local playerPath="scripts/entity/tactical/player";
    local tailHooks=::Hooks.BBClass[playerPath].RawHooks;
    requireThat(tailHooks.top().Mod.getID()=="mod_background_perks"
        && ::Hooks.getMod("mod_background_perks").getQueuedFunctions().top().getBucket()==::Hooks.QueueBucket.VeryLate,
        "Starting Perks registers the final player hook via the real VeryLate bucket");
    ::Hooks.__registerClass(playerPath,player);
    ::Hooks.__processRawHooks(playerPath);
    ::World.getTime <- @() {Days=1};
    local originalRand=::Math.rand;
    ::Math.rand=@(a,b) 20;
    player.setStartValuesEx(["background.hackflows_berserker"]);
    requireThat(player.baseRuns==1 && player.hasPerk("perk.berserk") && player.hasPerk("perk.hackflows.battle_flow")
        && !player.hasPerk("perk.hackflows.full_force") && player.m.PerkPoints==3 && player.m.PerkPointsSpent==5,
        "real VeryLate recruit hook admits a 20 percent XBE Battle Flow roll, rejects 5 percent Full Force and preserves perk points");
    player.unlocks.clear(); ::Math.rand=@(a,b) 21;
    player.setStartValuesEx(["background.hackflows_berserker"]);
    requireThat(player.baseRuns==2 && !player.hasPerk("perk.hackflows.battle_flow") && player.hasPerk("perk.berserk"),
        "roll 21 misses the 20 percent XBE Battle Flow chance while guaranteed Berserk remains");
    ::Math.rand=originalRand;
    requireThat(::errors.len()==0,"no error applying actual player raw hooks");
    local sourceSkill="scripts/skills/skill";
    ::Hooks.__registerClass(sourceSkill,{m={},getDescription=@() "description",getName=@() "name"});
    local grantedId="perk.hackflows.battle_flow";
    ::include(::Const.Perks.LookupMap[grantedId].Script);
    local flow=::perk_hackflows_battle_flow;
    local actor={fatigue=30,dirty=false,getFatigue=function(){return this.fatigue;},setFatigue=function(v){this.fatigue=v;},
        setDirty=function(v){this.dirty=v;},getTile=@() "tile",isAlliedWith=@(target) target=="ally"};
    flow.m.Container <- {getActor=@() actor}; flow.getContainer <- function(){return this.m.Container;};
    flow.m.Overlay <- "status_effect_112"; flow.spawnIcon <- @(icon,tile) null;
    local attack={getFatigueCost=@() 8};
    flow.onTargetKilled("ally",attack);
    requireThat(!actor.dirty && actor.fatigue==30,"Battle Flow ignores allied kills");
    flow.onTargetKilled("enemy",attack); flow.onTargetKilled("enemy",attack);
    requireThat(actor.dirty && actor.fatigue==22,"actual granted Battle Flow refunds one attack per turn");
    flow.onTurnStart(); flow.onTargetKilled("enemy",attack);
    requireThat(actor.fatigue==14,"Battle Flow refreshes on next turn");
    requireThat(::errors.len()==0,"no error running granted Battle Flow script");
    local sample={ClassName="location",m={Resources=400,Loot={list=[],function add(item){list.push(item);}}},unique=false,
        Const=::Const,World={EntityManager={get=function(){return this;},getSettlements=@() [{getTile=@() "settlement",getFlags=@() {get=@(key) false}}]}},
        getTile=@() {getDistanceTo=@(t) 20},isLocationType=function(t){return this.unique;},
        new=@(script) script,logWarning=::logWarning,getTooltip=@() [],onSpawned=function(){this.m.Loot.list.push("vanilla");}};
    local path="scripts/entity/world/location";
    ::Hooks.__registerClass(path,sample);
    ::Hooks.__processRawHooks(path);
    local previousRand=::Math.rand;
    ::Math.rand=@(a,b) a;
    sample.onSpawned();
    requireThat(sample.m.Loot.list.len()==1 && sample.m.Loot.list[0]=="scripts/items/"+::Const.Items.Artifacts[0],"Camps eligible distant location awards an actual artifact script on a winning roll");
    sample.unique=true; sample.onSpawned();
    requireThat(sample.m.Loot.list.len()==2 && sample.m.Loot.list[1]=="vanilla","Camps preserves base spawn loot at a unique location");
    sample.unique=false; ::Math.rand=@(a,b) b; sample.onSpawned();
    requireThat(sample.m.Loot.list.len()==3 && sample.m.Loot.list[2]=="vanilla",
        "Camps losing roll delegates through Stronghold and preserves vanilla loot");
    local manager=sample.World.EntityManager;
    manager.getSettlements=@() [{getTile=@() "base",getFlags=@() {get=@(key) true}}];
    local originalSettlements=manager.getSettlements;
    sample.m.Resources=0; sample.getTile=@() {getDistanceTo=@(t) 0}; sample.onSpawned();
    requireThat(sample.m.Loot.list.len()==4 && sample.m.Loot.list[3]=="vanilla" && manager.getSettlements==originalSettlements,
        "Camps sees nearby player base before Stronghold filters base calls and restores settlement function identity");
    ::Math.rand=previousRand;
    requireThat(::errors.len()==0,"no error applying actual Camps location hook");
    local function inherited(path,parentPath,prototype){
        local code="return ::inherit(\""+parentPath+"\", ::samplePrototype);";
        ::samplePrototype <- prototype;
        return compilestring(code,path+".nut")();
    }
    local p=inherited("scripts/entity/world/settlements/buildings/tavern_building","scripts/entity/world/settlements/buildings/building",{onUpdateDraftList=function(list){list.push("vanilla") }});
    local draft=[]; p.onUpdateDraftList(draft);
    requireThat("hackflows_isBuilding" in p && draft[0]=="vanilla" && draft.find("hackflows/barkeep_background")!=null,"XBE tavern building appends Barkeep under real legacy inherit");
    local attachedBase={ClassName="attached_location",m={},create=@() null,onSerialize=@(out) null,onDeserialize=@(input) null};
    ::Hooks.__registerClass("scripts/entity/world/attached_location", attachedBase);
    p=inherited("scripts/entity/world/attached_locations/wheat_fields_location","scripts/entity/world/attached_location",{m={},active=false,isActive=function(){return this.active;},create=@() null,onSerialize=@(out) null,onDeserialize=@(input) null});
    draft=[]; p.onUpdateDraftList(draft); p.active=true; p.onUpdateDraftList(draft);
    requireThat("hackflows_isAttachedLocation" in p && draft.len()==1 && draft[0]=="hackflows/cook_background","XBE active wheat field extends recruit draft once");
    attachedBase.create(); attachedBase.upgrade();
    requireThat(attachedBase.getLevel()==2,"Stronghold queued attached-location hook initializes and upgrades the base while XBE draft remains active");
    p=inherited("scripts/entity/world/settlements/small_swamp_village","scripts/entity/world/settlement",{m={DraftList=[]},updateRoster=@(force=false) null,create=function(){this.m.DraftList.push("vanilla");}});
    p.create();
    requireThat("hackflows_isSettlement" in p && p.m.DraftList[0]=="vanilla" && p.m.DraftList.find("hackflows/druid_background")!=null,"XBE swamp village recruits Druid and preserves base create");
    ::runVP4Checks(requireThat);
    ::runXBEChecks(requireThat);
    requireThat(::errors.len()==0 && !::quitRequested,"no loader or hook errors and no quit request after all VP5 behavior checks");
}
try{run(); print("SUITE PASS "+::mode+"\n");} catch(error){print("SUITE FAIL "+::mode+" "+error+"\n"); throw error;}
