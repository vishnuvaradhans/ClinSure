import test from "node:test";
import assert from "node:assert/strict";
import {screeningProgress} from "./progress.js";
test("waiting and upload never pretend inference succeeded",()=>{
  for(const props of [{},{loading:true,stage:"uploading",image:true}])assert.ok(screeningProgress(props).every(s=>s.state!=="Completed"));
});
test("actual model start proves quality pass but not successful inference",()=>{
  const rows=screeningProgress({loading:true,stage:"model_analyzing",image:true});
  assert.equal(rows[1].state,"Completed");assert.equal(rows[2].state,"Processing");assert.equal(rows[3].state,"Waiting");
});
test("quality rejection displays skipped downstream stages",()=>{
  const rows=screeningProgress({result:{status:"image_retake_required",image_quality:{usable:false},safety:null}});
  assert.equal(rows[1].state,"Retake required");assert.match(rows[2].state,/Skipped/);assert.match(rows[3].state,/Skipped/);assert.equal(rows[4].state,"Not generated");
});
test("disabled model is unavailable; mock is never real completion",()=>{
  const result={status:"completed",image_quality:{usable:true},safety:{},model_outputs:{inference_success:false}};
  assert.match(screeningProgress({result})[2].state,/Unavailable/);
  result.model_outputs={is_mock:true,inference_success:true};assert.equal(screeningProgress({result})[2].state,"Mock demo");
});
test("typed results skip optional image stages and network error never claims a referral",()=>{
  assert.match(screeningProgress({result:{status:"completed",safety:{}}})[2].state,/Skipped/);
  assert.equal(screeningProgress({loading:false,error:"offline"})[4].state,"Not confirmed · retry");
});
