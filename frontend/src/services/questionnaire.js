const flags = [[true,"Yes"],[false,"No"],[null,"Not sure"]];
export const questions = [
  ["body_area","Where is the spot?",[["face","Face / Scalp"],["trunk","Trunk / Back"],["arms","Arms / Hands"],["legs","Legs / Feet"],["other","Other"]]],
  ["duration","How long has it been there?",[["under_week","< 1 week"],["weeks","1–4 weeks"],["months","1–3 months"],["over_three","> 3 months"]]],
  ["changed","Has it changed in size, shape or color?",flags],
  ["bleeding_or_nonhealing","Is it bleeding, oozing, crusting or not healing?",flags],
  ["inflammation","Is there spreading redness or swelling, warmth or pus?",flags],
  ["fever_or_severe_pain","Do you have fever or severe pain with this spot?",flags],
];

export function normalize(answers, note = "") {
  const symptoms = Object.fromEntries(questions.map(([key,,choices]) => {
    const value = answers[key] ?? null;
    if (value !== null && !choices.some(([v]) => v === value)) throw new Error("Invalid answer");
    return [key,value];
  }));
  return {...symptoms, note:note.trim() || null};
}

export function validCandidate(candidate) {
  return candidate && Object.keys(candidate).length === questions.length &&
    questions.every(([key,,choices]) => Object.hasOwn(candidate,key) &&
      (candidate[key] === null || choices.some(([v]) => v === candidate[key])));
}
