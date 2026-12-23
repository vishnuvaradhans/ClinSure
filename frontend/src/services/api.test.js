import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { getHealth, submitScreening, validateScreeningResult } from "./api.js";

function safetyFields(level, image = false, review = false) {
  return {
    human_review_required: review,
    safety: {
      policy_version: "phase5-v1", questionnaire_referral_level: level,
      questionnaire_reason_codes: ["TEST_QUESTIONNAIRE"], questionnaire_human_review_required: false,
      questionnaire_urgency_preserved: true, image_assessment_requested: image,
      ai_signal_used_as_evidence: false, human_review_triggers: image ? ["MODEL_DOMAIN_UNCERTAIN"] : [],
      reason_codes: review ? ["HUMAN_REVIEW_REQUIRED"] : [],
    },
    uncertainty: {
      assessed: image, uncertain: image, domain_status: image ? "UNVERIFIED" : "NOT_APPLICABLE",
      reason_codes: image ? ["MODEL_DOMAIN_UNCERTAIN"] : [],
      metrics: {top_score:null, second_score:null, top_score_margin:null, score_sum:null, prediction_count:0},
      thresholds: {model_confidence:.8, top_score_margin:.2, score_sum_tolerance:.01},
    },
    contradiction: {status: image ? "COMPARISON_UNAVAILABLE" : "NOT_APPLICABLE",
      reason_codes: image ? ["COMPARISON_UNAVAILABLE"] : [], rule_ids:[]},
  };
}

const originalFetch = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = originalFetch;
});

test("health request accepts a healthy backend", async () => {
  globalThis.fetch = async () => Response.json({ status: "healthy" });
  assert.deepEqual(await getHealth(), { status: "healthy" });
});
test("screening sends JSON and accepts the completed result", async () => {
  const receipt = {
    ...safetyFields("CLINICAL_REVIEW"),
    status: "completed",
    referral_level: "CLINICAL_REVIEW",
    reason_codes: ["FEVER_PRESENT"],
    message: "A healthcare professional should review this case.",
  };
  globalThis.fetch = async (url, options) => {
    assert.equal(url, "http://localhost:8000/api/screening");
    assert.equal(options.method, "POST");
    assert.deepEqual(JSON.parse(options.body), {
      patient_id: "fictional-test",
    });
    return Response.json(receipt);
  };
  assert.deepEqual(
    await submitScreening({ patient_id: "fictional-test" }),
    receipt,
  );
});
test("422 gives a field-level validation error", async () => {
  globalThis.fetch = async () =>
    Response.json(
      {
        detail: [
          {
            loc: ["body", "symptoms", "pain"],
            msg: "Input should be a valid boolean",
          },
        ],
      },
      { status: 422 },
    );
  await assert.rejects(
    submitScreening({}),
    /Validation error: symptoms → pain/,
  );
});
test("network failure explains backend unavailability", async () => {
  globalThis.fetch = async () => {
    throw new TypeError("Failed to fetch");
  };
  await assert.rejects(submitScreening({}), /Backend unavailable/);
});
test("unexpected HTTP errors never become referrals", async () => {
  globalThis.fetch = async () =>
    new Response("server failure", { status: 500 });
  await assert.rejects(
    submitScreening({}),
    /Unexpected API error \(HTTP 500\)/,
  );
});
test("malformed JSON never becomes a referral", async () => {
  globalThis.fetch = async () => new Response("not-json");
  await assert.rejects(submitScreening({}), /unreadable response/);
});
test("legacy receipt cannot be displayed as a completed referral", async () => {
  globalThis.fetch = async () =>
    Response.json({ status: "received", referral_level: null });
  await assert.rejects(submitScreening({}), /Unexpected screening response/);
});
test("aborted request gives timeout feedback", async () => {
  globalThis.fetch = async () => {
    throw new DOMException("aborted", "AbortError");
  };
  await assert.rejects(submitScreening({}), /too long to respond/);
});

const quality = {
  usable: true,
  blur_score: 150,
  blurry: false,
  brightness_score: 120,
  contrast_score: 40,
  width: 512,
  height: 512,
  issues: [],
};
const retakeResult = {
  status: "image_retake_required",
  referral_level: null,
  reason_codes: ["IMAGE_TOO_DARK"],
  message: "Please upload a clearer image.",
  image_quality: { ...quality, usable: false, issues: ["IMAGE_TOO_DARK"] },
  model_outputs: null,
  model_confidence: null,
};

test("image submission uses FormData and lets browser set the boundary", async () => {
  const file = new File(["synthetic"], "synthetic.png", { type: "image/png" });
  globalThis.fetch = async (url, options) => {
    assert.equal(url, "http://localhost:8000/api/screening");
    assert.equal(options.headers, undefined);
    assert.ok(options.body instanceof FormData);
    assert.deepEqual(JSON.parse(options.body.get("questionnaire")), {
      patient_id: "demo",
    });
    assert.equal(options.body.get("image").name, "synthetic.png");
    return Response.json({
      ...safetyFields("ROUTINE_REVIEW", true, true),
      status: "completed",
      referral_level: "ROUTINE_REVIEW",
      reason_codes: [],
      message: "Review recommended.",
      image_quality: quality,
    });
  };
  assert.equal(
    (await submitScreening({ patient_id: "demo" }, file)).image_quality.usable,
    true,
  );
});

test("image retake is a valid result without a referral", async () => {
  globalThis.fetch = async () => Response.json(retakeResult);
  assert.equal((await submitScreening({})).status, "image_retake_required");
});

test("a failed quality result cannot masquerade as a completed referral", async () => {
  globalThis.fetch = async () =>
    Response.json({
      ...retakeResult,
      status: "completed",
      referral_level: "SELF_CARE",
    });
  await assert.rejects(submitScreening({}), /Unexpected screening response/);
});

test("a retake cannot contain fake model output", async () => {
  globalThis.fetch = async () =>
    Response.json({ ...retakeResult, model_outputs: { prediction: "fake" } });
  await assert.rejects(submitScreening({}), /Unexpected screening response/);
});

test("image error messages are preserved for safe upload rejection", async () => {
  globalThis.fetch = async () =>
    Response.json(
      {
        detail: {
          code: "IMAGE_CORRUPTED",
          message: "The image could not be read.",
        },
      },
      { status: 422 },
    );
  await assert.rejects(submitScreening({}), /The image could not be read/);
});

test("plain-text body limit response gets clear file-size feedback", async () => {
  globalThis.fetch = async () =>
    new Response("Content Too Large", { status: 413 });
  await assert.rejects(submitScreening({}), /5 MiB/);
});

test("null result is safely rejected", async () => {
  globalThis.fetch = async () => Response.json(null);
  await assert.rejects(submitScreening({}), /Unexpected screening response/);
});

test("an uploaded image requires quality feedback in the response", async () => {
  globalThis.fetch = async () =>
    Response.json({
      status: "completed",
      referral_level: "SELF_CARE",
      reason_codes: [],
      message: "Prototype",
    });
  await assert.rejects(
    submitScreening({}, new File(["x"], "x.png", { type: "image/png" })),
    /Unexpected screening response/,
  );
});

const modelResult = {
  model_name: "clinsure-demo-fake", model_revision: "demo", mode: "mock", is_mock: true,
  inference_success: true, error: null, reason_codes: ["MODEL_MOCK"],
  top_prediction: "DEMO_PATTERN_A", confidence: .6,
  predictions: [{ label: "DEMO_PATTERN_A", score: .6 }, { label: "DEMO_PATTERN_B", score: .4 }],
};
const completedImage = { ...safetyFields("SELF_CARE", true, true), status: "completed", referral_level: "HUMAN_REVIEW", reason_codes: ["NO_RULE_TRIGGERS"],
  message: "Prototype result", image_quality: quality, model_outputs: modelResult, model_confidence: .6 };
const demoFile = () => new File(["synthetic"], "demo.png", {type:"image/png"});
function streaming(events, split = false) {
  const data = new TextEncoder().encode(events.map(e => JSON.stringify(e)).join("\n") + "\n");
  return new Response(new ReadableStream({ start(controller) {
    if (split) { for (let i=0;i<data.length;i+=13) controller.enqueue(data.slice(i,i+13)); }
    else controller.enqueue(data);
    controller.close();
  }}), { headers: {"Content-Type":"application/x-ndjson"} });
}
test("stream reports backend stages and handles split chunks", async () => {
  const stages = [];
  globalThis.fetch = async (url, options) => {
    assert.equal(options.headers.Accept,"application/x-ndjson");
    assert.equal(options.headers["Content-Type"], undefined);
    return streaming([
      {type:"progress",stage:"quality_checking"}, {type:"progress",stage:"quality_passed"},
      {type:"progress",stage:"model_demo"}, {type:"result",result:completedImage}
    ], true);
  };
  const result = await submitScreening({},demoFile(),s => stages.push(s));
  assert.deepEqual(stages,["quality_checking","quality_passed","model_demo"]);
  assert.equal(result.model_outputs.is_mock,true);
});
test("quality failure never reports an analyzing stage", async () => {
  const stages=[];
  globalThis.fetch = async () => streaming([{type:"progress",stage:"quality_checking"},{type:"result",result:retakeResult}]);
  assert.equal((await submitScreening({},demoFile(),s => stages.push(s))).status,"image_retake_required");
  assert.deepEqual(stages,["quality_checking"]);
});
test("model stage before quality approval is rejected", async () => {
  globalThis.fetch=async()=>streaming([{type:"progress",stage:"model_analyzing"}]);
  await assert.rejects(submitScreening({},demoFile(),()=>{}),/before image quality passed/);
});
test("truncated stream does not yield a referral", async () => {
  globalThis.fetch=async()=>streaming([{type:"progress",stage:"quality_checking"}]);
  await assert.rejects(submitScreening({},demoFile(),()=>{}),/before a result arrived/);
});
test("stream image validation errors retain useful feedback", async () => {
  globalThis.fetch=async()=>streaming([{type:"error",code:"IMAGE_CORRUPTED",message:"The image could not be read."}]);
  await assert.rejects(submitScreening({},demoFile(),()=>{}),/could not be read/);
});
test("model failure is separate from a valid referral", async () => {
  const failure={...modelResult, mode:"local",is_mock:false,inference_success:false,error:"MODEL_UNAVAILABLE",
    reason_codes:["MODEL_UNAVAILABLE"],top_prediction:null,confidence:null,predictions:[]};
  globalThis.fetch=async()=>Response.json({...completedImage,model_outputs:failure,model_confidence:null});
  assert.equal((await submitScreening({},demoFile())).referral_level,"HUMAN_REVIEW");
});
test("malformed scores and mislabeled mocks are rejected", async () => {
  for(const patch of [{confidence:2},{is_mock:false},{predictions:[{label:"X",score:"0.6"}]},{error:"unexpected"}]) {
    globalThis.fetch=async()=>Response.json({...completedImage,model_outputs:{...modelResult,...patch}});
    await assert.rejects(submitScreening({},demoFile()),/Unexpected screening response/);
  }
});

test("phase 4 image response cannot masquerade as a phase 5 safety result", async () => {
  const {safety, uncertainty, contradiction, ...oldResult} = completedImage;
  globalThis.fetch = async () => Response.json(oldResult);
  await assert.rejects(submitScreening({},demoFile()), /Unexpected screening response/);
});
test("malformed safety metrics and flags are rejected before rendering", async () => {
  for (const patch of [
    {human_review_required:"yes"},
    {safety:{...completedImage.safety,questionnaire_urgency_preserved:false}},
    {safety:{...completedImage.safety,human_review_triggers:null}},
    {uncertainty:{...completedImage.uncertainty,metrics:{top_score:"0.8"}}},
    {uncertainty:{...completedImage.uncertainty,thresholds:null}},
    {contradiction:{status:"invented",reason_codes:[],rule_ids:[]}},
  ]) {
    globalThis.fetch = async () => Response.json({...completedImage,...patch});
    await assert.rejects(submitScreening({},demoFile()), /Unexpected screening response/);
  }
});
test("priority referral with human review is accepted without client reinterpretation", async () => {
  const result={...completedImage,...safetyFields("PRIORITY_REVIEW",true,true),referral_level:"PRIORITY_REVIEW",
    message:"Prompt medical evaluation is recommended."};
  globalThis.fetch = async () => Response.json(result);
  assert.deepEqual(await submitScreening({},demoFile()),result);
});
test("a retake cannot carry completed safety metadata", async () => {
  globalThis.fetch = async () => Response.json({...retakeResult,safety:completedImage.safety});
  await assert.rejects(submitScreening({}),/Unexpected screening response/);
});

test("urgent skin referral survives a rejected photo only with explicit review and no inference",()=>{
  const result = {...safetyFields("PRIORITY_REVIEW",true,true),status:"completed",
    referral_level:"PRIORITY_REVIEW",reason_codes:["FEVER_OR_SEVERE_PAIN","IMAGE_RETAKE_REQUIRED"],
    message:"Prompt medical evaluation is recommended.",image_quality:{usable:false,issues:["IMAGE_TOO_DARK"]},
    model_outputs:null,model_confidence:null};
  assert.equal(validateScreeningResult(result,true),result);
  for(const change of [{reason_codes:[]},{human_review_required:false},{model_outputs:{}},{referral_level:"SELF_CARE"}]){
    assert.throws(()=>validateScreeningResult({...result,...change},true));
  }
});
