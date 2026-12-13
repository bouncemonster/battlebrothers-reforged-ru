::runVP41Checks <- function(requireThat) {
    requireThat(::Hooks.getMod("mod_druid").getVersionString()=="0.5.2" && ::Hooks.getMod("mod_necro").getVersionString()=="0.5.2" && ::MSU.hasMod("mod_druid") && ::MSU.hasMod("mod_necro"), "VP4.1 both author queues register exact 0.5.2 mods in real MH and MSU");
    requireThat(typeof ::DynamicPerks=="string" && ::Const.Perks.Druid.len()==8 && ::Const.Perks.Necro.len()==8,
        "VP4.1 both Vanilla perk configs coexist with one DynamicPerks sentinel");
    requireThat(::Druid.BackgroundScript=="hackflows/druid_background", "VP4.1 Druid queue routes origin to the existing XBE background");
    local bg=::druid_background;
    ::vp41Register("scripts/skills/backgrounds/hackflows/druid_background",bg);
    bg.create();
    requireThat(bg.m.ID=="background.hackflows_druid" && bg.m.HiringCost==1400 && bg.m.DailyCost==14 && bg.m.Icon=="druid/background_druid.png",
        "VP4.1 actual Druid hook replaces XBE create while keeping its single background identity");
    requireThat(bg.onChangeAttributes().Bravery[0]==5 && bg.onChangeAttributes().Bravery[1]==12 && "onAdded" in bg,
        "VP4.1 XBE background receives real Druid methods and actual attribute range");
    local chances=::BgPerks.chances.hackflows_druid;
    local expected={pathfinder=33,fortified_mind=33,["hackflows.flesh_on_the_bones"]=50,["druid.entangle"]=5,
      ["druid.hatch"]=3,["druid.beastform"]=4,["druid.beast_aura"]=2,["druid.beast_rage"]=2,["druid.venom"]=2};
    local same=chances.len()==expected.len(); foreach(k,v in expected) same=same && k in chances && chances[k]==v;
    requireThat(same,"VP4.1 real Druid queue installs all nine exact Starting Perks probabilities");
    local player=::vp41_player, oldRand=::Math.rand;
    player.unlocks.clear(); ::Math.rand=@(a,b) 5;
    player.setStartValuesEx(["background.hackflows_druid"]);
    requireThat(player.hasPerk("perk.druid.entangle") && !player.hasPerk("perk.druid.beastform") && player.m.PerkPoints==3 && player.m.PerkPointsSpent==5,
        "VP4.1 actual VeryLate recruitment grants Druid Entangle at roll 5 and preserves perk points");
    player.unlocks.clear(); ::Math.rand=@(a,b) 6;
    player.setStartValuesEx(["background.hackflows_druid"]);
    requireThat(!player.hasPerk("perk.druid.entangle") && !player.hasPerk("perk.druid.beastform"),
        "VP4.1 recruitment roll 6 misses all new Druid perk chances");
    ::Math.rand=oldRand;
    player.unlocks.clear(); player.unlocks.push("perk.druid.regrowth");
    requireThat(!player.unlockPerk("perk.druid.beastform") && !player.hasPerk("perk.druid.beastform"),
        "VP4.1 real Druid player guard blocks Beastform for an existing Nature perk");

    // Actual AC onUse + actual Druid raw hook, with engine actor/spawn/graphics boundaries.
    ::include("scripts/companions/onequip/companions_unleash");
    local unleash=::vp41Skill(::companions_unleash);
    ::vp41Register("scripts/companions/onequip/companions_unleash",unleash); unleash.create();
    local ai={behaviors=[],finalized=0,getBehavior=function(id){return this.behaviors.len()?this.behaviors[0]:null;},
      addBehavior=function(b){this.behaviors.push(b);},finalizeBehaviors=function(){this.finalized++;}};
    local beast={m={Hitpoints=100},morale=3,hp=0,dirty=false,scales=0,
      setItem=@(i) null,setName=@(n) null,setVariant=@(v) null,setFaction=function(f){this.m.Faction<-f;},
      applyCompanionScaling=function(){this.scales++;},setMoraleState=function(v){this.morale=v;},
      setHitpoints=function(v){this.hp=v;},setDirty=function(v){this.dirty=v;},getAIAgent=@() ai,
      isPlacedOnMap=@() true,isAlliedWithPlayer=@() true,getTile=@() "beast-tile"};
    local auraSkills={hasSkill=@(id) id=="perk.druid.beast_aura",getSkillByID=@(id) null};
    local distance=2;
    local master={m={},getSkills=@() auraSkills,getFaction=@() ::Const.Faction.Player,
      isAlive=@() true,isDying=@() false,isPlacedOnMap=@() true,
      getTile=@() {getDistanceTo=@(t) distance},getSprite=@(n) {getBrush=@() {Name="player-socket"}}};
    local item={m={Wounds=25},entity=null,getScript=@() "scripts/companions/types/companions_wardog",getName=@() "Test Hound",
      getVariant=@() 0,getArmorScript=@() null,setEntity=function(e){this.entity=e;},getEntity=function(){return this.entity;},isUnleashed=@() true};
    unleash.m.Item=item;unleash.m.Container <- {hasSkill=@(id) false,getActor=@() master};
    local savedSpawn=::Tactical.spawnEntity,savedNew=::new;
    ::Tactical.spawnEntity=function(script,x,y){return beast;};
    ::new=function(path){if(path=="scripts/ai/tactical/behaviors/ai_protect")return {engineBehavior=path};return savedNew(path);};
    ::World.getTime=@() {Days=1,IsDaytime=true};
    requireThat(unleash.onUse(master,{Coords={X=1,Y=2}}) && unleash.m.IsUsed && unleash.m.IsHidden && beast.hp==75 && beast.scales==1,
        "VP4.1 actual AC unleash executes companion scaling wounds and once-per-battle state");
    requireThat(beast.m.druid_master instanceof ::WeakTableRef && beast.m.druid_master.get()==master && beast.morale==::Const.MoraleState.Confident && ai.behaviors.len()==1 && ai.finalized==1,
        "VP4.1 Druid AC hook uses actual MSU weakref and attaches confident pack protection");
    ::Druid.onBeastJoinedPack(master,beast);
    requireThat(ai.behaviors.len()==1 && ai.finalized==1,"VP4.1 Druid pack protection is idempotent");
    ::Tactical.spawnEntity=savedSpawn;::new=savedNew;
    ::include("scripts/skills/effects/druid_beast_aura_effect");
    local aura=::vp41Skill(::druid_beast_aura_effect);aura.create();aura.m.Container <- {getActor=@() beast};
    ::Tactical.State <- {isBattleEnded=@() false};
    ::Tactical.Entities <- {getInstancesOfFaction=@(id) [master]};
    local properties={Bravery=20};aura.onAfterUpdate(properties);
    requireThat(aura.isAuraActive() && properties.Bravery==30 && !aura.m.IsHidden,"VP4.1 actual Beast Aura receiver adds 10 resolve at distance 2");
    distance=3;properties.Bravery=20;aura.onAfterUpdate(properties);
    requireThat(!aura.isAuraActive() && properties.Bravery==20 && aura.m.IsHidden,"VP4.1 actual Beast Aura receiver stops beyond its two-tile range");

    // Exact MSU helper and actual Necro raise skill: resurrected corpse + generated skill event.
    local weak=::MSU.asWeakTableRef(master);
    requireThat(weak instanceof ::WeakTableRef && weak.get()==master && ::MSU.asWeakTableRef(weak)==weak,"VP4.1 exact MSU asWeakTableRef wraps table and preserves an existing weak wrapper");
    local released={};local expired=::MSU.asWeakTableRef(released);released=null;
    requireThat(expired.isNull() && ::MSU.isNull(expired),"VP4.1 engine weakref fixture expires and actual MSU detects null");
    ::include("scripts/skills/perks/perk_necro_flesh_of_iron");
    local flesh=::vp41Skill(::perk_necro_flesh_of_iron);flesh.create();
    local head={value=80,getArmor=function(){return this.value;},getArmorMax=@() 100,setArmor=function(v){this.value=v;}};
    local body={value=20,getArmor=function(){return this.value;},getArmorMax=@() 100,setArmor=function(v){this.value=v;}};
    local socket={brush="",setBrush=function(v){this.brush=v;}};
    local undead={m={Items={getItemAtSlot=@(slot) slot==::Const.ItemSlot.Head?head:body}},getSprite=@(n) socket,
      baseResurrections=0,onResurrected=function(info){this.baseResurrections++;},onPlacedOnMap=@() null,
      onActorKilled=@(actor,tile,skill) null,onFactionChanged=@() null,onDeath=@(killer,skill,tile,fatality) null,
      onDamageReceived=@(attacker,skill,hit) 0,setHitpoints=@(hp) null,
      checkMorale=function(change,difficulty,type=0,icon="",noNewLine=false){return change;}};
    ::vp41Register("scripts/entity/tactical/actor",undead);
    local events={calls=0,updates=0,m={},callSkillsFunction=function(name,args,update,alive){this.calls++;local argv=[flesh];argv.extend(args);flesh[name].acall(argv);if(update)this.updates++;}};
    ::vp41Register("scripts/skills/skill_container",events);
    auraSkills.onRaiseUndead <- function(e){events.onRaiseUndead(e);};
    ::vp41Register("scripts/skills/actives/raise_undead",{m={},create=@() null});
    ::include("scripts/skills/actives/necro_raise_undead");
    local raise=::vp41Skill(::necro_raise_undead);raise.raise_undead <- {create=@() null};raise.create();
    raise.m.Container <- {hasSkill=@(id) id=="perk.necro.mastery" || id=="perk.necro.range"};
    raise.onAfterUpdate({});
    requireThat(raise.m.ActionPointCost==4 && raise.m.FatigueCost==15 && raise.m.MaxRange==6,"VP4.1 actual Necro skill applies 4 AP 15 fatigue and six-tile upgraded range");
    local corpse={Faction=9,IsPlayer=false};
    ::Tactical.Entities.onResurrect <- function(p,animate){undead.onResurrected(p);return undead;};
    raise.spawnUndead(master,{Properties={get=@(key) corpse}});
    requireThat(corpse.Faction==::Const.Faction.PlayerAnimals && corpse.necro_master instanceof ::WeakTableRef && corpse.necro_master.get()==master && socket.brush=="player-socket",
        "VP4.1 actual Necro spawn marks corpse with real MSU weakref player-animal faction and player socket");
    requireThat(events.calls==1 && events.updates==1 && head.value==100 && body.value==50 && undead.baseResurrections==1 && undead.m.necro_RaisedByPlayer && undead.m.necro_master.get()==master,
        "VP4.1 actual Necro actor resurrection and MSU generated event execute Flesh of Iron with 30-percent restoration and cap");

    // Engine discovers origin script paths; source definitions and Rosetta tree wrappers are real.
    local scenarioBase=::vp41Register("scripts/scenarios/world/starting_scenario",{m={},isDroppedAsLoot=@(item) false,getName=function(){return this.m.Name;},getDescription=function(){return this.m.Description;}});
    local originRU={
      druid="[p=c][img]gfx/ui/events/event_25.png[/img][/p][p]Дикое было в вашей крови ещё до того, как у вас появились для него слова. Теперь по миру странствуют двое, и дикая чаща идёт за вами.\n\n[color=#bcad8c]Волк и Медведь:[/color] Вы начинаете вдвоём: один принял звериный облик и бьётся клыком и когтем, другой призывает зверей и врачует раны собратьев.\n[color=#bcad8c]Игровые персонажи:[/color] Вы проиграете, лишь если погибнут оба - и Волк, и Медведь.\n[color=#bcad8c]Лесное чутьё:[/color] В лесу ваш отряд идёт скорым шагом и видит дальше под пологом крон.[/p]",
      necro="[p=c][img]gfx/ui/events/event_76.png[/img][/p][p]После многих лет изучения смерти вокруг себя, вы нашли способ обратить ее. В каком-то смысле.\n\n[color=#bcad8c]Персонаж игрока:[/color] Этот некромант — вы. Не умирайте, вас некому поднять.\n[color=#bcad8c]Изгой:[/color] Люди с подозрением относятся к вашему ремеслу. Стартовые отношения холодны, и ваши люди ожидают повышенной платы.\n[color=#bcad8c]Пушечное мясо:[/color] Вы всегда знаете где найти всяких калек, неудачников и прочего материала для трупов за горстку крон. Толковые наемники готовы присоединяться к вам реже. Вы можете нанять 25 ребят, а в бой взять 16.[/p]"
    };
    local origins=[];
    foreach(name in ["druid","necro"]) {
        local path="scripts/scenarios/world/"+name+"_scenario";
        requireThat(::IO.enumerateFiles("scripts/scenarios/world").find(path)!=null,"VP4.1 engine script discovery sees new "+name+" origin");
        ::include(path);local origin=getroottable()[name+"_scenario"];origin.setdelegate(getroottable());
        foreach(k,v in {ID="",Name="",Description="",Difficulty=0,Order=0,IsFixedLook=false}) if(!(k in origin.m))origin.m[k]<-v;
        origin.getName <- scenarioBase.getName;origin.getDescription <- scenarioBase.getDescription;origin.isDroppedAsLoot <- scenarioBase.isDroppedAsLoot;
        ::vp41Register(path,origin);::vp41Tree("scripts/scenarios/world/starting_scenario",path,origin);origin.create();origins.push(origin);
        requireThat(origin.m.ID=="scenario."+name && origin.isValid(),"VP4.1 actual "+name+" origin creates and validates");
        ::Rosetta.activate("ru");local ruName=origin.getName(),ruDesc=origin.getDescription();
        ::Rosetta.activate(null);local enName=origin.getName(),enDesc=origin.getDescription();::Rosetta.activate("ru");
        requireThat(ruName==(name=="druid"?"Волк и Медведь":"Годный Некромант") && ruDesc==originRU[name]
            && enName==origin.m.Name && enDesc==origin.m.Description,"VP4.1 actual "+name+" origin getters localize name and description and restore exact Off text");
        print("VP41 ORIGIN\t"+origin.m.ID+"\t"+ruName+"\t"+ruDesc+"\n");
    }
    requireThat(origins[1].m.MeatBackgrounds.find("hackflows/leper_background")!=null && origins[1].m.MeatBackgrounds.find("hackflows/drifter_background")!=null,
        "VP4.1 actual Necro origin recognizes both XBE cheap recruit additions");
    local drafts=["hunter_background","poacher_background","hackflows/druid_background","necro_background"];
    origins[0].onUpdateDraftList(drafts);
    requireThat(drafts.len()==2 && drafts[0]=="hackflows/druid_background" && drafts[1]=="necro_background","VP4.1 actual Druid origin filter retains one XBE Druid route and Necro");

    // Exact selected RU strings; numeric and markup substitutions come through actual Rosetta.
    local pairs=[
      ["Master raising undead. Use [color=green]4 AP[/color] and [color=green]25%[/color] less fatigue to raise.","Мастер поднятия нежити. Тратит только [color=green]4 ОД[/color] и на [color=green]25%[/color] меньше выносливости для поднятия мертвецов."],
      ["The restoration won't stop after a corpse is raised, but continue at [color=green]10[/color] hitpoints per turn.","Восстановление не прекращается после поднятия трупа, а продолжается со скоростью [color=green]10[/color] ОЗ за ход."],
      ["[color=green]Альрик[/color] heals for 17 points and restores some armor","[color=green]Альрик[/color] восстанавливает 17 ОЗ и часть брони"],
      ["[color=green]Бруно[/color] is wreathed in healing growth","[color=green]Бруно[/color] окутан исцеляющей порослью"],
      ["Beasts know you for their alpha. They keep to your side, act confidently and never run while close to you.","Звери признают в вас вожака. Они держатся рядом, ведут себя уверенно и не бегут, пока вы близко."]
    ];
    foreach(i,pair in pairs) {
        local ru=::Rosetta.translate(pair[0]);::Rosetta.activate(null);local off=::Rosetta.translate(pair[0]);::Rosetta.activate("ru");
        if(ru!=pair[1])print("VP41 RU MISMATCH "+i+" "+ru+"\n");
        requireThat(ru==pair[1] && off==pair[0],"VP4.1 exact RU and Off numeric/actor/markup sample "+i);
    }
    foreach(group in [::Const.Perks.Druid,::Const.Perks.Necro]) foreach(def in group) {
        local originalName=def.Name,originalTooltip=def.Tooltip;
        ::Rosetta.activate(null);local off=::Const.Perks.findById(def.ID),offName=off.Name,offTip=off.Tooltip;
        ::Rosetta.activate("ru");local ru=::Const.Perks.findById(def.ID),ruName=ru.Name,ruTip=ru.Tooltip;
        requireThat(ruName!=originalName && ruTip!=originalTooltip && offName==originalName && offTip==originalTooltip,
            "VP4.1 fresh Off then real RU perk lookup preserves original and localizes "+def.ID);
        ::Rosetta.activate(null);
        requireThat(::Rosetta.translate(originalTooltip)==originalTooltip,
            "VP4.1 direct Off translation preserves exact source tooltip "+def.ID);
        local switched=::Const.Perks.findById(def.ID);
        requireThat(switched.Name==ruName && switched.Tooltip==ruTip,
            "VP4.1 observed base Rosetta limitation keeps already mutated perk strings after RU-to-Off "+def.ID);
        ::Rosetta.activate("ru");
    }
    print("VP41 FINDING\tExisting Rosetta 0.5.0 mutates perk definitions; RU-to-Off does not restore previously translated perk objects. Fresh Off and direct translation are tested separately.\n");
    local rawDesc=::Druid.BackgroundMethods.onBuildDescription.call(bg), ruDesc=::Rosetta.translate(rawDesc);
    local count=function(s,term){local n=0,start=0;for(local pos;(pos=s.find(term,start))!=null;start=pos+term.len())n++;return n;};
    requireThat(ruDesc!=rawDesc && count(ruDesc,"%name%")==count(rawDesc,"%name%") && count(ruDesc,"|")==count(rawDesc,"|") && count(ruDesc,"{")==3 && count(ruDesc,"}")==3,
        "VP4.1 real Druid background template translation preserves all name placeholders and choice structure");
    local desc="Raises a corpse to fight for you as undead. Will attack your enemies but otherwise cannot really be controlled.";
    local glued="Поднимает труп, чтобы он сражался за вас в качестве нежити.Атакует ваших врагов, но в остальном не поддаётся контролю.";
    local spaced="Поднимает труп, чтобы он сражался за вас в качестве нежити. Атакует ваших врагов, но в остальном не поддаётся контролю.";
    local key="scripts/skills/actives/necro_raise_undead.Description", patched=::Hooks.hasMod("mod_bbru_vp41_ru");
    requireThat(::Rosetta.translate(desc,key)==(patched?spaced:glued) && ::Rosetta.translate(desc)==(patched?spaced:glued),
        patched?"VP4.1 RU overlay corrects the actual Necro description with and without its ID":"VP4.1 pinned author Necro description exposes exact missing-space defect before overlay");
    ::Rosetta.activate(null);
    requireThat(::Rosetta.translate(desc,key)==desc && ::Rosetta.translate(desc)==desc,"VP4.1 Necro description Off preserves exact source English with and without ID");
    ::Rosetta.activate("ru");
    print("VP41 SPACING\t"+(patched?"after":"before")+"\t"+::Rosetta.translate(desc,key)+"\n");
    if(patched) {
        requireThat(::BBRUVP41RU.Status=="applied" && ::BBRUVP41RU.Fields==1,"VP4.1 actual RU overlay queue reports one corrected field");
        local callback=::Hooks.getMod("mod_bbru_vp41_ru").getQueuedFunctions()[0].getFunction();
        local map=::Rosetta.maps.ru,active=::Rosetta.active;
        local equal=function(a,b){if(a.len()!=b.len())return false;foreach(k,v in a)if(!(k in b)||b[k]!=v)return false;return true;};
        local ids=clone map.ids,strs=clone map.strs;
        callback();
        requireThat(equal(ids,map.ids)&&equal(strs,map.strs)&&::Rosetta.active==active,"VP4.1 repeat actual RU callback changes no lookup entries or active locale");
        foreach(which in ["ids","strs"]) {
            map.ids[key]=glued;map.strs[desc]=glued;
            if(which=="ids")map.ids[key]="Чужой перевод ID";else map.strs[desc]="Чужой перевод строки";
            ids=clone map.ids;strs=clone map.strs;callback();
            requireThat(::BBRUVP41RU.Status=="source_text_mismatch"&&equal(ids,map.ids)&&equal(strs,map.strs),"VP4.1 RU callback preserves foreign "+which+" entry and all dictionary data");
        }
        foreach(which in ["Necro","Rosetta"]) {
            map.ids[key]=glued;map.strs[desc]=glued;
            local target=getroottable()[which],oldVersion=target.Version;target.Version="0.0.0";
            ids=clone map.ids;strs=clone map.strs;callback();target.Version=oldVersion;
            requireThat(equal(ids,map.ids)&&equal(strs,map.strs)&&::Rosetta.active==active,"VP4.1 RU callback rejects mismatched "+which+" version without map or locale changes");
        }
        map.ids[key]=glued;map.strs[desc]=glued;callback();
        requireThat(::BBRUVP41RU.Status=="applied"&&map.ids[key]==spaced&&map.strs[desc]==spaced,"VP4.1 exact author lookup values allow final RU correction after guard probes");
    }
    requireThat(::errors.len()==0 && !::quitRequested,"VP4.1 no new loader or hook errors across the targeted joint behavior paths");
};
