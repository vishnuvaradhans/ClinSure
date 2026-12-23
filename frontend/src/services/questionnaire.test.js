import test from "node:test";
import assert from "node:assert/strict";
import {normalize,validCandidate} from "./questionnaire.js";

test("partial intake preserves null and excludes retired fields",()=>{
  const data=normalize({body_area:"arms",changed:false,fever_or_severe_pain:null,numbness:true}," bite ");
  assert.deepEqual(data,{body_area:"arms",duration:null,changed:false,bleeding_or_nonhealing:null,
    inflammation:null,fever_or_severe_pain:null,note:"bite"});
  assert.throws(()=>normalize({changed:"false"}));
});
test("skin voice candidate and tap answers normalize identically",()=>{
  const input={body_area:"face",duration:"weeks",changed:true,bleeding_or_nonhealing:false,
    inflammation:null,fever_or_severe_pain:true};
  assert.ok(validCandidate(input));
  assert.deepEqual(normalize(input),{...input,note:null});
  assert.ok(!validCandidate({...input,duration:"12"}));
  assert.ok(!validCandidate({...input,patient_id:"x"}));
});
