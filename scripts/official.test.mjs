import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

// Run only the reviewed official examples in the unprivileged validation job.
function load(name, api) {
  const commands = {};
  const source = readFileSync(`Plugins/Official/${name}/${name}.actPlugin`, "utf8");
  runInNewContext(source, { ActOne: { ...api, command: (id, fn) => { commands[id] = fn; } } });
  return commands;
}

test("Bundle Extractor requests one controlled extraction", async () => {
  let calls = 0;
  await load("BundleExtractor", {project: { extractSavedBundle: () => calls++ }}).extract();
  assert.equal(calls, 1);
});

test("Fountain Fix restores dialogue spacing", async () => {
  let result;
  await load("FountainFix", {
    lines: () => ["JOHN", "", "(quietly)", "", "Hello."].map(rawText => ({rawText})),
    replaceScript: text => { result = text; return {ok:true}; },
    ui: { alert() {} }
  }).fix();
  assert.equal(result, "JOHN\n(quietly)\nHello.");
});

test("Every Line creates a separate script with only the chosen character's dialogue", async () => {
  const commands = load("EveryLineByCharacter", {
    scriptName: () => "Sample",
    characters: () => [{name:"ALICE"}],
    lines: () => [["heading","INT. ROOM - DAY"], ["character","ALICE"], ["dialogue","Hello."],
      ["character","BOB"], ["dialogue","Hi."]].map(([kind,rawText]) => ({kind,rawText,displayText:rawText})),
    ui: {surface() {}},
    createScript: (name,text) => ({name,text})
  });
  const result = await commands.create({value:"ALICE"});
  assert.equal(result.name, "Sample_ALICE_Dialogue");
  assert.match(result.text, /Hello\./);
  assert.doesNotMatch(result.text, /Hi\./);
});
