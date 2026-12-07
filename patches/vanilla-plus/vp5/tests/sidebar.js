// Input on stdin: exact source strings in en, ru, screen.
// Executes screen from the reviewed ZIP without editing or patching its source.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const data = JSON.parse(fs.readFileSync(0, 'utf8'));
const english = ['Main', 'Visuals', 'Warehouse', 'Roster', 'Buildings', 'Locations', 'Upgrade', 'Misc'];
const russian = ['Обзор', 'Облик', 'Склад', 'Гарнизон', 'Здания', 'Объекты', 'Улучшение', 'Разное'];
const names = ['MainModule', 'VisualsModule', 'StashModule', 'RosterModule', 'BuildingsModule', 'LocationsModule', 'UpgradeModule', 'MiscModule'];
let assertions = 0;
function equal(actual, expected) { assert.deepStrictEqual(actual, expected); assertions++; }

function render(localeSource) {
  const calls = [];
  const button = { removeClass() { return this; }, addClass() { return this; } };
  const row = { createTextButton(text, callback) { calls.push({ text, callback }); return button; } };
  const context = {
    Stronghold: {},
    console,
    MSUUIScreen: function () {},
    WorldTownScreenAssets: function () {},
    MSU: { iterateObject(object, callback) { Object.keys(object).forEach(key => callback(key, object[key])); } },
    $() { return row; }
  };
  context.registerScreen = (id, screen) => { equal(id, 'StrongholdScreen'); context.screen = screen; };
  context.$.each = (object, callback) => Object.keys(object).forEach(key => callback(key, object[key]));
  for (const name of names) context['StrongholdScreen' + name] = function () {};
  context.window = context;
  vm.createContext(context);
  if (localeSource !== null) vm.runInContext(localeSource, context, { filename: 'exact-locale-table.js' });
  vm.runInContext(data.screen, context, { filename: 'exact-fixed-stronghold_screen.js' });
  context.screen.mModuleOptionsContainer = {
    createList() { return { findListScrollContainer() { return { append() {} }; } }; }
  };
  context.screen.createModuleOptionsButtons();
  equal(calls.length, 8);
  const clicked = [];
  context.screen.switchModule = moduleId => clicked.push(moduleId);
  calls.forEach(call => call.callback());
  equal(clicked, names);
  return {
    marker: context.Stronghold.Text?.BBRU_UI_2181 === true,
    buttons: calls.map(call => call.text),
    clickTargets: clicked
  };
}

const results = { en: render(data.en), ru: render(data.ru), missingTable: render(null) };
equal(results.en.marker, false);
equal(results.ru.marker, true);
equal(results.missingTable.marker, false);
equal(results.en.buttons, english);
equal(results.ru.buttons, russian);
equal(results.missingTable.buttons, english);
console.log(JSON.stringify({
  result: 'PASS',
  assertions,
  scope: 'Exact ZIP screen constructor and createModuleOptionsButtons, mocked DOM and unrelated module constructors',
  sourcePatchedInMemory: false,
  results
}));
