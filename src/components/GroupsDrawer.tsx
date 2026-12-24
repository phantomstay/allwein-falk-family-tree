import { COHORTS, cohortCounts } from "../lib/cohorts";
import type { Dataset } from "../types";

interface GroupsDrawerProps {
  dataset: Dataset;
  activeId: string;
  onClose: () => void;
  onSelect: (id: string) => void;
}

export function GroupsDrawer({ dataset, activeId, onClose, onSelect }: GroupsDrawerProps) {
  const counts = cohortCounts(dataset);
  const groups = [...new Set(COHORTS.map((cohort) => cohort.group))];

  return (
    <aside className="groups-drawer" aria-label="Historical groups">
      <div className="groups-head">
        <div>
          <h2>Groups</h2>
          <p>Choose one to see only those people, and their lines to you, in every view.</p>
        </div>
        <button type="button" className="icon-btn" onClick={onClose} aria-label="Close groups">
          ×
        </button>
      </div>
      {groups.map((group) => (
        <section key={group}>
          {group !== "All" ? <h3>{group}</h3> : null}
          <div className="groups-list">
            {COHORTS.filter((cohort) => cohort.group === group).map((cohort) => (
              <button
                key={cohort.id}
                type="button"
                className={activeId === cohort.id ? "is-active" : ""}
                onClick={() => onSelect(cohort.id)}
              >
                <span>{cohort.label}</span>
                <em>{counts[cohort.id] ?? 0}</em>
              </button>
            ))}
          </div>
        </section>
      ))}
    </aside>
  );
}
