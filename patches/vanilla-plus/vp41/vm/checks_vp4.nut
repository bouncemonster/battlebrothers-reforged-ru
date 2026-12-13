// Additional assertions over actual author definitions in synthetic game fixtures.
::runVP4Checks <- function(requireThat) {
    foreach(id in ["mod_camps_and_artifacts","mod_backgrounds_and_events","mod_background_perks","mod_hackflows_perks",
        "mod_standout_enemies","mod_retinue_ups","mod_AC","mod_rosetta","mod_msu","mod_modern_hooks","stdlib","mod_hooks",
        "mod_bbru_vp4_fixes","mod_bbru_xbe_ru"]) {
        if(!::Hooks.hasMod(id)) continue;
        local mod=::Hooks.getMod(id);
        print("REGISTRY\t"+id+"\t"+mod.getVersionString()+"\t"+mod.getCompatibilityData().len()+"\n");
        foreach(dep in mod.getCompatibilityData()) {
            local version=dep.Version==null?"*":typeof dep.Version=="float"?dep.Version.tostring():dep.Version.getVersionString();
            local op="none"; foreach(key,value in ::Hooks.Operator) if(value==dep.Operator)op=key;
            print("DEPENDENCY\t"+id+"\t"+dep.getModID()+"\t"+
                (dep.CompatibilityType==::Hooks.CompatibilityType.Requirement?"required":"incompatible")+"\t"+op+"\t"+version+"\n");
        }
    }
    requireThat(::Hooks.hasMod("mod_standout_enemies") && ::Hooks.hasMod("mod_retinue_ups") && ::Hooks.hasMod("mod_AC"),
        "all three VP4 gameplay mods registered in actual Modern Hooks");
    requireThat(::Hooks.getMod("mod_standout_enemies").getVersionString()=="1.4.1"
        && ::Hooks.getMod("mod_retinue_ups").getVersionString()=="1.3.0"
        && ::Hooks.getMod("mod_AC").getVersionString()=="2.1",
        "actual registry has pinned Standout 1.4.1 Retinue 1.3.0 and AC 2.1");
    local levelScripts=::Hooks.JSFiles.filter(@(i,path) path.find("_levelup_changes.js")!=null);
    requireThat(::LevelUpChanges.version==0.4 && levelScripts.len()==1,
        "actual LevelUpChanges 0.4 guard leaves exactly one registered levelup JS across Retinue and Hackflow");

    // Standout: actual plan consumption, property mutation, XP and Russian name.
    local originalRand=::Math.rand;
    ::Math.rand=@(a,b) a;
    local updates={count=0};
    local fighter={m={Name="Орк-берсерк",XP=1000.0,ResurrectionValue=50.0,
        BaseProperties={Bravery=10},Skills={update=function(){updates.count++;}}},
        getName=function(){return this.m.Name;}};
    local plan={orc_berserker=[::StandoutEnemies.Quirk.Fearless]};
    local troop={Script="scripts/entity/tactical/enemies/orc_berserker",Variant=0};
    ::StandoutEnemies.setupEntity(plan,fighter,troop);
    requireThat(fighter.m.BaseProperties.Bravery==35 && updates.count==1
        && fighter.m.XP>1149.0 && fighter.m.XP<1151.0
        && fighter.m.ResurrectionValue>57.4 && fighter.m.ResurrectionValue<57.6
        && fighter.m.se_Quirk==::StandoutEnemies.Quirk.Fearless && plan.orc_berserker.len()==0,
        "Standout consumes one Fearless plan entry and applies bravery XP resurrection value and skill update");
    requireThat(fighter.m.Name=="Fearless Берсерк"
        && ::Rosetta.translate(fighter.m.Name)=="Бесстрашный Берсерк",
        "Standout uses native Russian short name and actual dynamic Rosetta translation");
    ::StandoutEnemies.setupEntity(plan,fighter,troop);
    requireThat(updates.count==1 && fighter.m.BaseProperties.Bravery==35,
        "Standout empty plan does not apply the consumed variant again");
    ::Math.rand=originalRand;

    // Retinue: actual hooks on synthetic follower/manager/screen boundaries.
    local function register(path,prototype) {
        ::Hooks.__registerClass(path,prototype);
        ::Hooks.__processRawHooks(path);
        return prototype;
    }
    local flags={values={},has=function(key){return key in this.values;},
        add=function(key){this.values[key]<-true;},remove=function(key){if(key in this.values)delete this.values[key];}};
    ::World.Flags <- flags;
    local follower=register("scripts/retinue/follower",{
        ClassName="blacksmith_follower",m={Name="Blacksmith",Cost=2000,Effects=["base-effect"]},
        getName=function(){return this.m.Name;},getTooltip=@() [],getID=@() "follower.blacksmith"});
    register("scripts/retinue/followers/blacksmith_follower",follower);
    local manager=register("scripts/retinue/retinue_manager",{
        m={Slots=[follower],Followers=[follower]},onDeserialize=@(input) null,
        setFollower=function(slot,next){this.m.Slots[slot]=next;return "base-set-follower";}});
    ::World.Retinue <- manager;
    local state={money=2999,assetResets=0,topbar=0,refreshes=0};
    ::World.Assets <- {getMoney=@() state.money,addMoney=function(value){state.money+=value;},
        resetToDefaults=function(){state.assetResets++;}};
    ::World.State <- {updateTopbarAssets=function(){state.topbar++;}};
    ::Const.UI.Error <- {NotEnoughMoney=71};
    local screen=register("scripts/ui/screens/world/world_campfire_screen",{
        refresh=function(){state.refreshes++;}});
    requireThat(follower.m.ru_promotion.Cost==3000 && follower.getTooltip().len()==1,
        "Retinue actual Blacksmith promotion costs 3000 and exposes a promotion hint");
    local denied=screen.ru_onSlotCtrlClicked(0);
    requireThat(denied.Result==::Const.UI.Error.NotEnoughMoney && state.money==2999
        && !manager.ru_isPromoted(follower) && state.refreshes==0,
        "Retinue insufficient funds changes neither money nor promotion state");
    state.money=3000;
    local accepted=screen.ru_onSlotCtrlClicked(0);
    requireThat(accepted.Result==0 && state.money==0 && manager.ru_isPromoted(follower)
        && follower.m.Cost==5000 && follower.m.Effects.len()==2
        && state.topbar==1 && state.refreshes==1 && state.assetResets==1,
        "Retinue paid promotion spends exactly 3000 sets flag extends effects and refreshes assets once");
    local again=screen.ru_onSlotCtrlClicked(0);
    requireThat(again.Result==999 && state.money==0 && follower.m.Effects.len()==2,
        "Retinue repeat promotion is a no-op without a second charge");
    local replaced=manager.setFollower(0,null);
    requireThat(replaced=="base-set-follower" && !manager.ru_isPromoted(follower)
        && follower.m.Cost==2000 && follower.m.Effects.len()==1,
        "Retinue replacing a follower demotes it and restores base cost and effects");

    // AC data modules are top-level game script definitions. Include the real
    // author modules explicitly because the standalone VM has no engine scanner.
    foreach(pair in [["Hitpoints",0],["Bravery",1],["Stamina",2],["Initiative",3],
        ["MeleeSkill",4],["RangedSkill",5],["MeleeDefense",6],["RangedDefense",7]])
        ::Const.Attributes[pair[0]] <- pair[1];
    ::Const.Strings.WardogNames <- ["Synthetic vanilla dog"];
    foreach(script in ["companions_library","companions_names","companions_quirks","rosetta_ru"])
        ::include("scripts/companions/"+script);
    requireThat(::Const.Companions.TypeList.len()==20 && ::Const.Companions.TypeList.TomeReanimation==19
        && ::Rosetta.translate("Beastmaster")=="Укротитель",
        "AC actual data modules define twenty types and load its existing Russian dictionary");

    // Instantiate XBE's author Druid create() against appearance/base-class fixtures.
    ::Const.Faces <- {AllMale=[],SmartMale=[]}; ::Const.Hair <- {WildMale=[],AllMale=[]};
    ::Const.HairColors <- {Young=[],Old=[]}; ::Const.Beards <- {Wild=[],All=[]}; ::Const.Bodies <- {Muscular=[],Skinny=[]};
    local backgroundDefaults={ID="",Name="",Icon="",BackgroundDescription="",GoodEnding="",BadEnding="",
        HiringCost=0,DailyCost=0,ExcludedTalents=[],Excluded=[],Titles=[],Faces=[],Hairs=[],HairColors=[],Beards=[],
        BeardChance=0,Bodies=[],Level=1};
    local backgroundBase=register("scripts/skills/backgrounds/character_background",{
        m=clone backgroundDefaults,create=@() null,getName=@() "synthetic background",
        getNameOnly=@() "synthetic background",onBuildDescription=@() "synthetic description"});
    ::include("scripts/skills/backgrounds/hackflows/druid_background");
    local druid=::druid_background;
    druid.setdelegate(getroottable());
    // The engine normally merges base m fields during inheritance. This fixture
    // supplies those fields explicitly; Druid's author create() remains unchanged.
    foreach(key,value in backgroundDefaults) if(!(key in druid.m)) druid.m[key]<-value;
    druid.character_background <- backgroundBase;
    druid.create();
    requireThat(druid.m.ID=="background.hackflows_druid",
        "XBE actual Druid create supplies the ID consumed by AC compatibility branch");
    ::Const.EntityType <- {Player=1};
    ::Const.LevelXP <- [0,1000000,2000000];
    ::Const.Combat <- {GlobalXPMult=1.0,GlobalXPVeteranLevelMult=1.0};
    local handler={id="",m={Type=::Const.EntityType.Player},isNull=@() false,getLevel=@() 10};
    handler.getSkills <- function(){local id=this.id;return {hasSkill=@(key) key==id};};
    local container={isNull=@() false,getActor=@() handler};
    ::acFixture <- {m={},setEntity=@(entity) null,getContainer=@() container};
    local companion=compilestring("return ::inherit(\"scripts/items/accessory/accessory\", ::acFixture);",
        "scripts/items/accessory/wardog_item.nut")();
    companion.setdelegate(getroottable());
    requireThat("addXP" in companion && "getType" in companion && companion.m.Level==1,
        "AC accessory foundation attaches through the actual legacy inheritance hook");
    foreach(spec in [
        {id="",type=::Const.Companions.TypeList.Wardog,expected=67,name="ordinary handler"},
        {id=druid.m.ID,type=::Const.Companions.TypeList.Wardog,expected=93,name="XBE Druid"},
        {id="background.companions_beastmaster",type=::Const.Companions.TypeList.Wardog,expected=87,name="Beastmaster"},
        {id="background.houndmaster",type=::Const.Companions.TypeList.Wardog,expected=80,name="Houndmaster"},
        {id=druid.m.ID,type=::Const.Companions.TypeList.TomeReanimation,expected=67,name="Druid reanimation exclusion"}
    ]) {
        handler.id=spec.id; companion.m.Type=spec.type; companion.m.XP=0;
        companion.addXP(100);
        requireThat(companion.m.XP==spec.expected && companion.m.Level==1,
            "AC actual XP path "+spec.name+" yields "+spec.expected+" from 100 at handler level 10");
    }
    requireThat(::errors.len()==0,"no loader or hook errors in targeted seven-mod behavior checks");
    ::runCurseChecks(requireThat,::Hooks.hasMod("mod_bbru_vp4_fixes"));
    foreach(value in ["Fearsome Foursome!","A Divine Split","Cursed Thrust (modified)",
        "Once a member of an unrelated treasure hunting crew, Dietrich began a different story."])
        print("PATTERN SAMPLE\t"+value+"\t"+::Rosetta.translate(value)+"\n");
};
