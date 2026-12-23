import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { getCases, getCase, getAudit, updateFollowUp, getDemoMetrics, validateCase, validateFollowUp } from "./cases.js";

const originalFetch=globalThis.fetch;
afterEach(()=>{globalThis.fetch=originalFetch;});
const key="f04d6fe2-b840-4e34-8a72-4adfa477c801";
const follow={case_id:key,follow_up_status:"PENDING_REVIEW",note:"Fictional workflow",updated_at:"2026-09-21T01:00:00Z",revision:1};
const record={case_id:key,created_at:follow.updated_at,referral_level:"PRIORITY_REVIEW",human_review_required:true,status:"completed",is_seeded:true,data_label:"DEMO / FICTIONAL DATA",scenario:"Priority demo",follow_up:follow};

test("filters and pagination are encoded and validated",async()=>{
  globalThis.fetch=async(url)=>{assert.match(url,/human_review_required=false/);assert.match(url,/offset=12/);return Response.json({items:[record],total:13,limit:12,offset:12});};
  assert.equal((await getCases({human_review_required:false,offset:12})).items[0].referral_level,"PRIORITY_REVIEW");
});
test("case details preserve referral and fictional provenance",async()=>{
  globalThis.fetch=async()=>Response.json(record);
  assert.deepEqual(await getCase(key),record);
});
test("follow-up PATCH contains only editable fields and revision",async()=>{
  const changes={follow_up_status:"CLOSED",note:"Demo only",revision:1};
  globalThis.fetch=async(url,options)=>{assert.match(url,/\/api\/follow-ups\//);assert.equal(options.method,"PATCH");assert.deepEqual(JSON.parse(options.body),changes);return Response.json({...follow,...changes,revision:2});};
  assert.equal((await updateFollowUp(key,changes)).follow_up_status,"CLOSED");
  assert.equal(record.referral_level,"PRIORITY_REVIEW");
});
for(const [status,code,pattern] of [[404,"CASE_NOT_FOUND",/not found/],[404,"AUDIT_UNAVAILABLE",/unavailable/],[503,"DATABASE_UNAVAILABLE",/database is unavailable/],[503,"STORED_DATA_INVALID",/could not be validated/],[409,"FOLLOW_UP_CONFLICT",/changed elsewhere/]]) {
  test(`safe ${code} feedback`,async()=>{globalThis.fetch=async()=>Response.json({detail:{code}},{status});await assert.rejects(getCase(key),pattern);});
}
test("invalid follow-up state and missing demo provenance are rejected",()=>{
  assert.throws(()=>validateFollowUp({...follow,follow_up_status:"TREATED"}));
  assert.throws(()=>validateFollowUp({...follow,revision:0}));
  assert.throws(()=>validateCase({...record,data_label:"REAL PATIENT"}));
  assert.throws(()=>validateCase({...record,follow_up:{...follow,case_id:"b".repeat(36)}}));
});
test("malformed list or missing audit does not become invented data",async()=>{
  globalThis.fetch=async()=>Response.json({items:[{}],total:1,limit:12,offset:0});
  await assert.rejects(getCases(),/Unexpected demo/);
  globalThis.fetch=async()=>Response.json({case_id:key,timeline:[]});
  await assert.rejects(getAudit(key),/Unexpected demo/);
});
test("audit rejects a changed referral against the stored result",async()=>{
  const result=JSON.parse(readFileSync(new URL("../../../docs/examples/phase5-priority-low-score.json",import.meta.url),"utf8"));
  const audit={schema_version:1,case_id:result.case_id,timestamp:result.created_at,final_referral:"SELF_CARE",human_review_required:result.human_review_required,reason_codes:[],reasons:[],timeline:[{stage:"Final",status:"SELF_CARE",reason_codes:[]}],result};
  globalThis.fetch=async()=>Response.json(audit);
  await assert.rejects(getAudit(result.case_id),/Unexpected demo/);
});
test("metrics validate numbers and explicitly identify demo totals",async()=>{
  const value={total_cases:5,priority_reviews:1,human_reviews:1,pending_follow_ups:4,data_label:"PROTOTYPE / DEMO METRICS"};
  globalThis.fetch=async()=>Response.json(value);
  assert.deepEqual(await getDemoMetrics(),value);
  globalThis.fetch=async()=>Response.json({...value,total_cases:-1});
  await assert.rejects(getDemoMetrics());
});
test("case API offline errors remain recoverable",async()=>{
  globalThis.fetch=async()=>{throw new TypeError("offline");};
  await assert.rejects(getCases(),/Backend unavailable/);
});
