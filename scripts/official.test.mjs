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

for (const scenes of [500, 800, 1200]) {
  test(`Fountain Fix preserves every scene in a ${scenes * 10}-line script`, async () => {
    const input = ["Title: The Crossing", "Author: A. Writer", ""];
    const expected = [...input];
    for (let i = 1; i <= scenes; i++) {
      const heading = `INT. PLATFORM ${i} - NIGHT`;
      const dialogue = `Train ${i} is here. வணக்கம்!`;
      input.push(heading, "", "She waits.", "", "MIRA", "", "(quietly)", "", dialogue, "");
      expected.push(heading, "", "She waits.", "", "MIRA", "(quietly)", dialogue, "");
    }
    expected.pop();
    const edits = [];
    const reports = [];
    await load("FountainFix", {
      lines: () => input.map(rawText => ({ rawText })),
      replaceScript: text => { edits.push(text); return { ok: true }; },
      ui: { alert: report => reports.push(report) }
    }).fix();
    assert.equal(edits.length, 1);
    assert.equal(edits[0], expected.join("\n"));
    assert.equal(reports.length, 1);
    assert.equal(reports[0].details[0].value, scenes * 2 + 1);
  });
}

test("Fountain Fix does not rewrite a clean long script", async () => {
  const lines = Array.from({length: 10000}, (_, i) => ({rawText: "Action " + i + "."}));
  let message;
  await load("FountainFix", {
    lines: () => lines,
    replaceScript: () => assert.fail("Unexpected edit"),
    ui: { alert: report => { message = report.message; } }
  }).fix();
  assert.equal(message, "Already Clean");
});
