export const questions = [["pain", "Is the affected area painful?"], ["worsening_pain", "Is the pain getting worse?"], ["swelling", "Is there swelling?"], ["redness", "Is there redness?"], ["spreading_redness", "Is the redness spreading?"], ["fever", "Do you have a fever?"], ["bleeding", "Is there bleeding?"], ["discharge", "Is there fluid or pus coming from the area?"], ["numbness", "Is there numbness or a loss of feeling?"], ["recent_injury", "Was there a recent injury?"], ["worsening_over_time", "Are the symptoms getting worse overall?"]];

export function branches(answers) {
  return {
    severity: answers.pain === true || answers.worsening_pain === true,
    detail: ["bleeding","numbness","recent_injury","worsening_over_time","spreading_redness","worsening_pain"]
      .some(key => answers[key] === true)
  };
}

export function normalize(form) {
  const flags = Object.fromEntries(questions.map(([key]) => [key, form.answers[key] ?? null]));
  const visible = branches(flags);
  const selection = value => value === "yes" ? true : value === "no" ? false : null;
  return {
    description: form.description.trim(), duration_days: Number(form.duration_days), ...flags,
    body_area: form.body_area?.trim() || null, onset: form.onset?.trim() || null,
    pain_severity: visible.severity ? form.pain_severity || null : null,
    previous_episode: selection(form.previous_episode), prior_care: selection(form.prior_care),
    additional_concerns: form.additional_concerns?.trim() || null,
    follow_up_detail: visible.detail ? form.follow_up_detail?.trim() || null : null
  };
}
