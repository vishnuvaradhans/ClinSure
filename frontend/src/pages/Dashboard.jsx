import {useEffect,useState} from "react";
import {Activity,AudioLines,ImagePlus,ShieldCheck,ArrowRight,ClipboardList} from "lucide-react";
import {useTranslation} from "react-i18next";
import Cases from "./Cases.jsx";
import CaseDetails from "./CaseDetails.jsx";
import Questionnaire from "./Questionnaire.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import SystemStatus from "../components/SystemStatus.jsx";
import LanguageSelector from "../components/LanguageSelector.jsx";
import "./cases.css";
export default function Dashboard(){
 const {t}=useTranslation();
 const [hash,setHash]=useState(window.location.hash);
 useEffect(()=>{const change=()=>setHash(window.location.hash);window.addEventListener("hashchange",change);return()=>window.removeEventListener("hashchange",change);},[]);
 const caseId=hash.startsWith("#/cases/")?hash.slice(8):null;
 const tracking=hash==="#/cases"||caseId!==null;
 const steps=[[ClipboardList,"Symptoms","Tell us what you have noticed."],[ImagePlus,"Optional photo","Add a photo for a quality check."],[ShieldCheck,"Safety check","Understand when more review is needed."],[ArrowRight,"Referral guidance","See your next step and its reasons."]];
 return <div className="app-shell patient-app">
 <a className="skip-link" href="#main-content">{t("Skip to content")}</a>
 <header className="site-header"><a className="brand" href="#" aria-label="ClinSure"><span className="brand-symbol"><Activity size={24}/></span>Clin<span>Sure</span></a><div className="header-tools"><details className="skin-notes"><summary>{t("Safety & Model Notes")}</summary>
 <div><p>{t("Demonstration only. Not clinically validated. Use fictional information; seek professional advice for health concerns.")}</p>
 <p>{t("Use a fictional skin lesion image without identifying details. General wounds and ordinary phone photos have not been validated for this demo.")}</p>
 <p>{t("ClinSure does not permanently store uploads. In local mode, images stay on this server. If a hosted model is configured, quality-approved images are sent to that provider; its data policy applies. Use fictional cases only.")}</p>
 <p>{t("Follow-up records are local demonstration records. No clinician is contacted and no appointment is booked.")}</p></div></details>
 <LanguageSelector/><ThemeToggle/></div></header>
 <main id="main-content" tabIndex={-1}><nav className="patient-nav" aria-label={t("Main navigation")}>{[["#","Home"],["#questionnaire","Screening"],["#voice","Voice"],["#/cases","Follow-up"]].map(([href,label])=><a key={href} href={href} aria-current={(href==="#/cases"?tracking:href==="#"?!hash||hash==="#":hash===href)?"page":undefined}>{t(label)}</a>)}</nav>
 {tracking?(caseId?<CaseDetails key={caseId} caseId={caseId}/>:<Cases/>):<>
 <section className="patient-hero" aria-labelledby="hero-title"><div className="hero-copy"><p className="eyebrow">{t("A clearer path to care")}</p><h1 id="hero-title">{t("Get the right next step, safely.")}</h1><p>{t("Answer six questions about a skin spot by touch or voice. A photo is optional.")}</p><div className="hero-actions"><a className="submit-button" href="#questionnaire">{t("Start Screening")}<ArrowRight size={18}/></a><a className="secondary-button" href="#voice"><AudioLines size={18}/>{t("Use Voice")}</a></div><SystemStatus/></div><aside className="care-summary"><ShieldCheck size={28} aria-hidden="true"/><h2>{t("Your answers. A clear next step.")}</h2><p>{t("Review your information, understand the guidance, and keep track of follow-up in one place.")}</p><a href="#/cases">{t("View Follow-up")}<ArrowRight size={17}/></a></aside></section>
 <section className="how-it-works" aria-labelledby="how-title"><h2 id="how-title">{t("How ClinSure works")}</h2><ol>{steps.map(([Icon,title,description],i)=><li key={title}><div className="step-heading"><Icon size={21} aria-hidden="true"/><span>{String(i+1).padStart(2,"0")}</span></div><h3>{t(title)}</h3><p>{t(description)}</p></li>)}</ol></section>
 <div id="voice"><Questionnaire initialMethod={hash==="#voice"?"VOICE":"TYPED"}/></div></>}
 </main><footer className="patient-footer">{t("Screening only · No diagnosis or clinical validation · Photos processed locally or by a configured host")}</footer></div>;
}
