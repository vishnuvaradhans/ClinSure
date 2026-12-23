import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import i18n, {patientText} from '../i18n.js';
import {createReadback} from './textToSpeech.js';

const locales=Object.fromEntries(['en','ta','hi'].map(lang=>[lang,JSON.parse(readFileSync(new URL(`../locales/${lang}.json`,import.meta.url),'utf8'))]));
test('fixed locales have identical nonempty translation keys',()=>{
  for(const lang of ['ta','hi']){
    assert.deepEqual(Object.keys(locales[lang]).sort(),Object.keys(locales.en).sort());
    for(const value of Object.values(locales[lang]))assert.ok(value.trim());
  }
});
test('language switching translates presentation without mutating backend codes or input',async()=>{
  const payload={referral_level:'PRIORITY_REVIEW',human_review_required:true,answers:{fever:true},note:'Fictional patient input'};
  const before=JSON.stringify(payload);
  for(const language of ['ta','hi','en']){
    await i18n.changeLanguage(language);
    assert.equal(patientText('Start Screening'),locales[language]['Start Screening']);
    assert.equal(patientText(payload.referral_level),'PRIORITY_REVIEW');
    assert.equal(patientText(payload.note),payload.note);
    assert.equal(patientText(payload),payload);
    assert.equal(JSON.stringify(payload),before);
  }
});
for(const language of ['ta','hi']){
  test(`${language} read-aloud speaks the exact displayed translation with a matching voice`,()=>{
    const text=locales[language]['Start Screening'];let spoken;
    const voice={lang:`${language}-IN`};
    const env={SpeechSynthesisUtterance:class{constructor(value){this.text=value;}},speechSynthesis:{getVoices:()=>[voice],speak:u=>{spoken=u;},cancel(){}}};
    const player=createReadback(text,()=>{},message=>assert.fail(message),'browser',env,language);
    assert.equal(spoken,undefined);player.play();assert.equal(spoken.text,text);assert.equal(spoken.voice,voice);player.stop();
  });
  test(`${language} read-aloud does not use an English voice when a matching voice is absent`,()=>{
    let error='';let spoke=false;
    const env={SpeechSynthesisUtterance:class{},speechSynthesis:{getVoices:()=>[{lang:'en-US'}],speak:()=>{spoke=true;},cancel(){}}};
    createReadback('unchanged',()=>{},m=>{error=m;},'browser',env,language).play();
    assert.equal(spoke,false);assert.match(error,/written result/);
  });
}
