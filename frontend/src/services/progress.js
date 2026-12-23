// Presentation of observed backend events/results, never simulated progress.
export function screeningProgress({result=null,stage="",loading=false,error="",image=false}={}) {
  const rows=[{name:"Symptoms",state:"Waiting"},{name:"Image quality",state:image?"Waiting":"Optional"},{name:"AI signal",state:image?"Waiting":"Optional"},{name:"Safety check",state:"Waiting"},{name:"Referral",state:"Waiting"}];
  if(result){
    rows[0].state="Received";
    const quality=result.image_quality,model=result.model_outputs;
    rows[1].state=!quality?"Skipped · no image":quality.usable?"Completed":"Retake required";
    rows[2].state=!quality?"Skipped · no image":!quality.usable?"Skipped · quality gate":model?.is_mock?"Mock demo":model?.inference_success?"Completed":"Unavailable · handled safely";
    rows[3].state=result.safety?"Completed":"Skipped · quality gate";
    rows[4].state=result.status==="completed"?"Completed":"Not generated";
    return rows;
  }
  if(loading){
    rows[0].state=["quality_checking","quality_passed","model_analyzing","model_demo"].includes(stage)?"Received":"Submitting";
    if(stage==="quality_checking")rows[1].state="Processing";
    if(["quality_passed","model_analyzing","model_demo"].includes(stage))rows[1].state="Completed";
    if(stage==="model_analyzing")rows[2].state="Processing";
    if(stage==="model_demo")rows[2].state="Processing mock";
    if(stage==="uploading")rows[1].state="Uploading";
  }
  if(error){
    for(const row of rows)if(["Submitting","Processing","Processing mock","Uploading"].includes(row.state))row.state="Not confirmed · retry";
    rows[4].state="Not confirmed · retry";
  }
  return rows;
}
