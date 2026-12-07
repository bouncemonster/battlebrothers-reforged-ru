'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const vm = require('node:vm');

const fs = require('node:fs');
const raw = fs.readFileSync(process.argv[2]);
const member = 'ui/mods/stronghold_ui_modules/stronghold_screen_roster_dialog_module.js';
const mode = 'protected';
const archive = process.argv[2];
const inputSHA = crypto.createHash('sha256').update(raw).digest('hex');
const source = raw.toString('utf8');
assert.equal(inputSHA, '75746b839b2f1a450d0fa69f67797f0ff65b4874947bdb0cf10f81724020f27b');
const P = 'roster.player';
const S = 'roster.stronghold';
class Element {
    constructor(data = {}) { this.values = {...data}; this.appendCount = 0; }
    data(key, value) { if (arguments.length === 1) return this.values[key]; this.values[key] = value; return this; }
    appendTo(parent) { this.parent = parent; this.appendCount++; return this; }
    detach() { this.parent = null; return this; }
    removeClass() { return this; }
    drop(callback) { this.dropCallback = callback; return this; }
}

function exercise({sourceTag = S, sourceHero = false, targetTag = P, targetHero = true, occupied = true}) {
    const requests = [];
    const context = {
        StrongholdScreenModuleTemplate: function () {},
        Stronghold: {Roster: {RosterOwner: {Player: P, Stronghold: S}}},
        $: x => x,
        SQ: {call: (handle, method, data) => requests.push({method, data: JSON.parse(JSON.stringify(data))})},
    };
    vm.createContext(context);
    vm.runInContext(source, context, {filename: member});
    const object = Object.create(context.StrongholdScreenRosterModule.prototype);
    const sourceBro = new Element({ID: 200, player: sourceHero, idx: 0, tag: sourceTag});
    const targetBro = occupied ? new Element({ID: 100, player: targetHero, idx: 0, tag: targetTag}) : null;
    const from = new Element({child: sourceBro, idx: 0, tag: sourceTag});
    const to = new Element({child: targetBro, idx: 0, tag: targetTag});
    const sourceRoster = {Slots: [from], BrothersList: [200], NumActive: 2, NumActiveMax: 33, NumActiveMin: 0};
    const targetRoster = {Slots: [to], BrothersList: [occupied ? 100 : null], NumActive: occupied ? 2 : 1, NumActiveMax: 27, NumActiveMin: 1};
    object.mStronghold = sourceTag === S ? sourceRoster : targetRoster;
    object.mPlayer = sourceTag === P ? sourceRoster : targetRoster;
    object.mPlayerRosterLimit = 25;
    object.mSelectedBrother = {Index: -1, Tag: null};
    object.mSQHandle = 'review-only';
    object.updateWages = () => {};
    object.createSlotDropHandler(to);
    const result = to.dropCallback.call(to, {}, {drag: from, drop: to, proxy: new Element({idx: 0}), brother: sourceBro});
    return {requests, result, sourceBro, targetBro, from, to};
}

const reverse = exercise({});
const normal = exercise({targetHero: false});
const empty = exercise({targetHero: false, occupied: false});
const directHero = exercise({sourceTag: P, sourceHero: true, targetTag: S, targetHero: false});
assert.equal(normal.requests.length, 2, 'ordinary cross-roster swap must preserve both moves');
assert.deepEqual(normal.requests.map(x => x.method), ['MoveAtoB', 'MoveAtoB']);
assert.equal(empty.requests.length, 1, 'ordinary move to empty slot must remain available');
assert.equal(directHero.requests.length, 0, 'existing direct player-character restriction must remain');
assert.equal(directHero.sourceBro.appendCount, 0);


    assert.equal(reverse.requests.length, 0, 'player-character destination must reject the entire swap before SQ calls');
    assert.equal(reverse.sourceBro.appendCount, 0, 'no partial UI move on rejection');
    assert.equal(reverse.targetBro.appendCount, 0, 'no player-character UI move on rejection');
    assert.equal(reverse.from.data('child').data('ID'), 200);
    assert.equal(reverse.to.data('child').data('ID'), 100);
    console.log(JSON.stringify({result: 'GUARD_PASS', mode, archive, inputSHA, scope: 'Exact final JS consumer; mocked DOM and SQ transport; no game', controls: {blockedReverseSwap: 0, ordinarySwap: 2, ordinaryEmptyMove: 1, directPlayerMove: 0}}));
