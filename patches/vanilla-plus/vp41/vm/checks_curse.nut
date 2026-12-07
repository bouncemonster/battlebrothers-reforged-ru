// Actual author cursed_effect, plus an optional separately supplied exact-hook add-on.
// Only actor/container/property/RNG/log services are synthetic.
::runCurseChecks <- function(requireThat,expectFixed) {
    if (!("scripts/skills/skill" in ::Hooks.BBClass)
        || ::Hooks.BBClass["scripts/skills/skill"].Prototype==null) {
        ::Hooks.__registerClass("scripts/skills/skill",{m={},getDescription=@() "description",getName=@() "name"});
    }
    ::Const.SkillType.StatusEffect <- 4;
    ::include("scripts/skills/cursed_effect");
    local prototype=::cursed_effect;
    // The main harness deliberately disables automatic VM debug discovery after
    // queue execution; submit this real prototype to the actual raw-hook phase.
    ::Hooks.__registerClass("scripts/skills/cursed_effect",prototype);
    ::Hooks.__processRawHooks("scripts/skills/cursed_effect");
    requireThat(::Hooks.BBClass["scripts/skills/cursed_effect"].RawHooks.len()==(expectFixed?1:0)
        && ::errors.len()==0,"actual raw-hook phase applies exactly the expected Cursed fix hook");
    local defaults={ID="",Name="",Icon="",IconMini="",Type=0,IsActive=false,IsStacking=false,IsRemovedAfterBattle=false};
    prototype.setdelegate(getroottable());
    foreach(key,value in defaults) if(!(key in prototype.m)) prototype.m[key]<-value;
    prototype.create();
    requireThat(prototype.m.ID=="standout_enemies.effects.cursed" && prototype.getName()=="Cursed",
        "unchanged author Cursed effect initializes against explicit base-skill fields");
    local originalRand=::Math.rand;
    local messages=[];
    ::Const.UI.getColorizedEntityName <- @(entity) "Curse fixture";
    ::Tactical.EventLog <- {log=function(message){messages.push(message);}};
    requireThat(!("actor" in getroottable()),"curse fixture supplies no global actor that could hide the vendor defect");
    foreach (spec in [
        {name="resistant visible winning roll",resistant=true,hidden=false,win=true},
        {name="resistant hidden winning roll",resistant=true,hidden=true,win=true},
        {name="nonresistant control",resistant=false,hidden=false,win=true},
        {name="resistant failing roll control",resistant=true,hidden=false,win=false}
    ]) {
        local state={rng=0,properties=0,hidden=0,container=0,actor=0};
        local victim={getCurrentProperties=function(){state.properties++;return {IsResistantToAnyStatuses=spec.resistant};},
            isHiddenToPlayer=function(){state.hidden++;return spec.hidden;}};
        local container={getActor=function(){state.actor++;return victim;}};
        local effect=clone prototype; effect.m=clone prototype.m;
        effect.getContainer <- function(){state.container++;return container;};
        ::Math.rand=function(a,b){state.rng++;return spec.win?a:b;};
        messages.clear();
        local result=null,error=null,success=spec.resistant && spec.win;
        try {result=effect.checkResist();} catch(e){error=e.tostring();}
        local observed;
        if (success && !expectFixed) {
            observed=error!=null && error.find("actor")!=null && state.hidden==0 && messages.len()==0;
            print("FINDING Standout 1.4.1 "+spec.name+": "+error+"\n");
        } else {
            observed=error==null && result==success && state.hidden==(success?1:0)
                && messages.len()==(success && !spec.hidden?1:0);
            if(messages.len()) observed=observed && messages[0]==
                "Curse fixture is unaffected by the curse thanks to his unnatural physiology";
        }
        observed=observed && state.properties==1 && state.container==1 && state.actor==1
            && state.rng==(spec.resistant?1:0);
        print("CURSE COUNTS "+spec.name+" rng="+state.rng+" properties="+state.properties+
            " container="+state.container+" actor="+state.actor+" hidden="+state.hidden+" log="+messages.len()+"\n");
        requireThat(observed,(expectFixed?"fixed ":"baseline ")+spec.name+" preserves required RNG property visibility and log behavior");
    }
    ::Math.rand=originalRand;
};

::runFocusedFixes <- function(requireThat) {
    local noRosetta=::mode=="fix-no-rosetta";
    local guarded=::mode=="fix-version-guard";
    local baseline=::mode=="fix-baseline";
    if(!noRosetta) ::include("scripts/config/!msu");
    ::include("scripts/config/!stdlib");
    ::include("scripts/config/modern_hooks");
    ::include("scripts/!mods_preload/!!redirect");
    if(!noRosetta) ::include("scripts/!mods_preload/!!z_msu_preload");
    ::include("scripts/!mods_preload/!!zz_modern_hooks_patch_mod_hooks");
    if(!noRosetta) ::include("scripts/!mods_preload/!rosetta");
    ::include("scripts/!mods_preload/!stdlib");
    ::include("scripts/!mods_preload/mod_modern_hooks");
    if(guarded) {
        // A declared-version fixture tests only the add-on guard, not an actual 1.4.2 release.
        ::Hooks.register("mod_standout_enemies","1.4.2","Synthetic Standout version guard");
        ::StandoutEnemies <- {Mod={}};
    } else ::include("scripts/!mods_preload/mod_standout_enemies");
    if(::mode=="fix-existing-ru") {
        ::Rosetta.add({mod={id="fixture_prior_translation",version="1"},author="harness",lang="ru"},
            [{en="Cursed",ru="Существующий перевод"}]);
    }
    if(::mode=="fix-other-lang") {
        ::Rosetta.add({mod={id="fixture_spanish_map",version="1"},author="harness",lang="es"},
            [{en="Fixture",es="Modelo"}]);
        ::Rosetta.activate("es");
    }
    if(!baseline) {
        local overlays=dofile("overlay_preloads.nut");
        requireThat(overlays.len()>0,"focused fixed case receives an explicitly hashed add-on");
        foreach(script in overlays) ::include(script);
    }
    if(!noRosetta) ::include("scripts/!mods_preload/msu");
    requireThat(::Hooks.__validateModCompatibility(),"focused case passes actual Modern dependency validation");
    ::include("scripts/!mods_preload/~~finalize");
    ::include("scripts/!mods_preload/~~modern_hooks");
    ::setdebughook(null);
    requireThat(::errors.len()==0,"focused case runs real author and add-on queues without errors");
    if(!baseline) requireThat(::Hooks.hasMod("mod_bbru_vp4_fixes"),"focused case registered the real add-on");
    ::runCurseChecks(requireThat,!baseline && !guarded);
    if(noRosetta) requireThat(!("Rosetta" in getroottable()),"add-on tolerates Rosetta absence");
    else {
        local expected=::mode=="fix-existing-ru"?"Существующий перевод":
            baseline || guarded || ::mode=="fix-other-lang"?"Cursed":"Проклят";
        requireThat(::Rosetta.translate("Cursed")==expected,"Cursed translation follows active language existing-entry and version guards");
        if(::mode=="fix-other-lang") requireThat(::Rosetta.active=="es","add-on keeps the selected non-Russian language");
    }
    if(guarded) {
        local warned=false;
        foreach(message in ::warnings) if(message.find("1.4.2")!=null && message.find("пропущено")!=null) warned=true;
        requireThat(warned,"unsupported declared Standout 1.4.2 emits skip warning and leaves vendor behavior unchanged");
    }
};
