import i18n from "i18next";
import {initReactI18next,useTranslation} from "react-i18next";
import en from "./locales/en.json" with {type:"json"};
import ta from "./locales/ta.json" with {type:"json"};
import hi from "./locales/hi.json" with {type:"json"};

let preferred="en";
try { const saved=globalThis.localStorage?.getItem("clinsure-language");if(["en","ta","hi"].includes(saved))preferred=saved; } catch { /* Storage is optional. */ }
i18n.use(initReactI18next).init({resources:{en:{translation:en},ta:{translation:ta},hi:{translation:hi}},lng:preferred,fallbackLng:"en",supportedLngs:["en","ta","hi"],keySeparator:false,nsSeparator:false,interpolation:{escapeValue:false},initImmediate:false});
function syncLanguage(language){
  if(typeof document!=="undefined")document.documentElement.lang=language;
  try {globalThis.localStorage?.setItem("clinsure-language",language);} catch { /* Switching still works. */ }
}
syncLanguage(preferred);
i18n.on("languageChanged",syncLanguage);

// Presentation only. Unknown strings (including user text) stay unchanged.
// Fixed source-message keys preserve each backend message variant without
// changing codes, payloads, audit records, or referral precedence.
export function patientText(value){
  if(typeof value!=="string"||!value.trim())return value;
  const key=value.replace(/\s+/g," ").trim();
  if(key.startsWith("Validation error:")||key.startsWith("Unexpected API error (HTTP"))return i18n.t("We could not complete this request. Please check your information and try again.");
  if(!i18n.exists(key))return value;
  return `${/^\s/.test(value)?" ":""}${i18n.t(key)}${/\s$/.test(value)?" ":""}`;
}
export function usePatientText(){const {i18n:instance}=useTranslation();return {tr:patientText,i18n:instance};}
export default i18n;
