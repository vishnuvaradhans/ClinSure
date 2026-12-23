import { LockKeyhole } from "lucide-react";

export default function ModuleCard({ icon: Icon, name, description, phase }) {
  return (
    <article
      className="module-card"
      aria-label={`${name}, planned, not available`}
    >
      <div className="module-top">
        <span className="module-icon">
          <Icon size={22} strokeWidth={1.6} />
        </span>
        <span className="planned">
          <LockKeyhole size={11} /> Planned
        </span>
      </div>
      <h3>{name}</h3>
      <p>{description}</p>
      <div className="module-phase">
        {phase}
        <span>Not enabled yet</span>
      </div>
    </article>
  );
}
