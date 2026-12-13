// Additional ENGINE boundaries only. No replacement for MSU.asWeakTableRef.
// WeakTableRef is a BB engine service absent from standalone Squirrel; wrap native weakref.
::WeakTableRef <- class {
    ref = null;
    constructor(value) {this.ref = value == null ? null : value.weakref();}
    function get() {return this.ref;}
    function isNull() {return this.get() == null;}
    function _get(key) {return this.get()[key];}
    function _set(key,value) {this.get()[key]=value;}
};
::Const.World.TerrainType <- {};
foreach(i,k in ["Ocean","Shore","Plains","Snow","Tundra","Hills","Mountains","Swamp","Forest","SnowyForest","LeaveForest","AutumnForest","Steppe","Desert","Oasis","Farmland","Badlands"])
    ::Const.World.TerrainType[k] <- i;
::Const.SkillOrder <- {Any=100,BeforeLast=900,VeryLast=1000};
::Const.SkillType.Active <- 4; ::Const.SkillType.StatusEffect <- 8;
::Const.Faction <- {Player=1,PlayerAnimals=2};
::Const.MoraleState <- {Fleeing=0,Breaking=1,Wavering=2,Steady=3,Confident=4};
::Const.AI <- {Behavior={ID={Protect=23}}};
::Const.MoraleCheckType <- {Default=0};
::Const.ItemSlot <- {Head=0,Body=1};
::Const.SkillType.Perk <- 16; ::Const.SkillOrder.Perk <- 200;
::IO.scriptFilenameByHash <- @(hash) hash;
// The engine supplies prototype registration, inheritance metadata and member defaults.
::vp41Register <- function(path,p) {
    p.setdelegate(getroottable());
    p.ClassName <- split(path,"/").top(); p.ClassNameHash <- path;
    ::Hooks.__registerClass(path,p); ::Hooks.__processRawHooks(path);
    return p;
};
::vp41Tree <- function(parent,path,p) {
    p.ClassNameHash <- path;
    foreach(info in ::Hooks.BBClass[parent].TreeHooks) info.hook.call(getroottable(),p);
};
::vp41Skill <- function(p) {
    p.setdelegate(getroottable());
    foreach(k,v in {ID="",Name="",Description="",Icon="",IconDisabled="",Order=0,Type=0,
      IsSerialized=true,IsActive=false,IsTargeted=false,IsStacking=false,IsAttack=false,IsTargetingActor=false,
      ActionPointCost=0,FatigueCost=0,MinRange=0,MaxRange=0,SoundVolume=1.0,IsRemovedAfterBattle=false,IsHidden=false})
        if(!(k in p.m)) p.m[k] <- v;
    if (!("getName" in p)) p.getName <- function(){return this.m.Name;};
    if (!("getDescription" in p)) p.getDescription <- function(){return this.m.Description;};
    if (!("getContainer" in p)) p.getContainer <- function(){return this.m.Container;};
    return p;
};
