import {useEffect,useState} from "react";
import {useTranslation} from "react-i18next";
import {getHealth} from "../services/api.js";
export default function SystemStatus(){
 const {t}=useTranslation();const [state,setState]=useState("checking"),[attempt,setAttempt]=useState(0);
 useEffect(()=>{let active=true;setState("checking");getHealth().then(()=>{if(active)setState("ready");}).catch(()=>{if(active)setState("offline");});return()=>{active=false;};},[attempt]);
 return <div className={`patient-status ${state}`}><span role="status">{t(state==="ready"?"System ready":state==="checking"?"Checking availability…":"Service temporarily unavailable. Please try again.")}</span>{state==="offline"&&<button type="button" className="secondary-button" onClick={()=>setAttempt(n=>n+1)}>{t("Try again")}</button>}</div>;
}
