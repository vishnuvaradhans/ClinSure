import test from "node:test";
import assert from "node:assert/strict";
import {normalize, questions, branches} from "./questionnaire.js";

test("missing and unknown answers stay null while explicit no survives", () => {
  const form = {description:"demo", duration_days:"1",answers:{fever:null,pain:false}};
  const data = normalize(form);
  assert.equal(data.pain,false);
  assert.equal(data.fever,null);
  assert.equal(data.bleeding,null);
  assert.ok(questions.every(([key]) => Object.hasOwn(data,key)));
});
test("branches discard stale details and never hide baseline flags", () => {
  const form = {description:"demo", duration_days:"0",answers:{pain:true,bleeding:true},
    pain_severity:"severe",follow_up_detail:"demo change"};
  assert.equal(normalize(form).pain_severity,"severe");
  assert.ok(branches(form.answers).detail);
  form.answers = {};
  assert.equal(normalize(form).pain_severity,null);
  assert.equal(normalize(form).follow_up_detail,null);
  assert.equal(normalize(form).worsening_pain,null);
});
