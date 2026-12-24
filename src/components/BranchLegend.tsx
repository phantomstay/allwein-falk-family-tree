import { BRANCH_COLORS } from "../lib/family";
import { BRANCH_LABELS } from "../lib/branch";

export function BranchLegend() {
  return (
    <aside className="branch-legend" aria-label="Family branch colors">
      {(
        [
          ["paternal", BRANCH_LABELS.paternal],
          ["arnold", BRANCH_LABELS.arnold],
          ["falk", BRANCH_LABELS.falk],
          ["hartman", BRANCH_LABELS.hartman],
        ] as const
      ).map(([quarter, label]) => (
        <span key={quarter} className="branch-legend-item">
          <i style={{ background: BRANCH_COLORS[quarter] }} />
          {label.split(" · ")[0]}
        </span>
      ))}
      <span className="branch-legend-item">
        <i className="shared-swatch" />
        Shared ancestor
      </span>
    </aside>
  );
}
