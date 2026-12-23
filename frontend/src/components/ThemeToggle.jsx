import { usePatientText } from "../i18n.js";
import { useState } from "react";
import { Moon, Sun } from "lucide-react";
export default function ThemeToggle() {
  const {
    tr,
    i18n
  } = usePatientText();
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme === "dark");
  function toggle() {
    const next = dark ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("clinsure-theme", next);
    } catch {/* Theme still works without storage. */}
    setDark(next === "dark");
  }
  return <button className="theme-toggle" type="button" onClick={toggle} aria-label={tr("Dark mode")} aria-pressed={dark} title={tr(dark ? "Switch to light mode" : "Switch to dark mode")}>
    {tr(dark ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />)}
    <span>{tr(dark ? "Light mode" : "Dark mode")}</span>
  </button>;
}
