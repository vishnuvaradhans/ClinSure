import {useTranslation} from "react-i18next";
export default function LanguageSelector(){
 const {i18n,t}=useTranslation();
 return <label className="language-selector"><span className="sr-only">{t("Interface language")}</span><select aria-label={t("Interface language")} value={i18n.resolvedLanguage||"en"} onChange={e=>i18n.changeLanguage(e.target.value)}><option value="en" lang="en">English</option><option value="ta" lang="ta">தமிழ்</option><option value="hi" lang="hi">हिन्दी</option></select></label>;
}
