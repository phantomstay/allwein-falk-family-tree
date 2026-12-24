import { useMemo, useState } from "react";
import { PanZoomStage } from "../components/PanZoomStage";
import { colorForPerson, inkForPerson } from "../lib/branch";
import { displayName, isUncertain, lifespan, personById } from "../lib/family";
import { cascadeLayout, elbowPath, pedigreeLayout, radialLayout } from "../lib/treeLayout";
import type { Dataset, Person, TreeLayoutId } from "../types";

interface TreeLayoutsViewProps {
  dataset: Dataset;
  layout: TreeLayoutId;
  selectedId: string | null;
  visibleIds: Set<string> | null;
  onSelect: (person: Person) => void;
}

export function TreeLayoutsView({ dataset, layout, selectedId, visibleIds, onSelect }: TreeLayoutsViewProps) {
  const maxAvailable = useMemo(() => dataset.people.reduce((max, person) => Math.max(max, person.generation || 1), 4), [dataset.people]);
  const [pedigreeDepth, setPedigreeDepth] = useState(Math.min(5, maxAvailable));
  const [hover, setHover] = useState<{ person: Person; x: number; y: number } | null>(null);
  const root = personById(dataset, dataset.rootPersonId);

  const graph = useMemo(() => {
    if (layout === "radial") return radialLayout(dataset, visibleIds);
    if (layout === "cascade") return cascadeLayout(dataset, visibleIds);
    return pedigreeLayout(dataset, visibleIds, pedigreeDepth);
  }, [dataset, layout, pedigreeDepth, visibleIds]);

  const helper =
    layout === "radial"
      ? "Click a name, or scroll to zoom, to go back in time."
      : layout === "cascade"
        ? "Drag to look around, with your parents and their parents to the left."
        : "Luke is at the top. Scroll for parents, grandparents, and earlier generations.";

  return (
    <div className="layouts-view">
      <p className="view-helper">{helper}</p>
      {layout === "pedigree" ? (
        <div className="pedigree-root-card">
          <p className="eyebrow">Root</p>
          <h2>{root ? displayName(root) : "Luke Allwein"}</h2>
          <p>{root?.bio?.split("\n")[0] ?? "The family chronicle begins here."}</p>
          {root ? (
            <button type="button" className="text-btn life-link" onClick={() => onSelect(root)}>
              Life and records
            </button>
          ) : null}
          <label className="depth-control">
            Generations
            <input
              type="range"
              min={3}
              max={maxAvailable}
              value={pedigreeDepth}
              onChange={(event) => setPedigreeDepth(Number(event.target.value))}
            />
            <span>{pedigreeDepth}</span>
          </label>
        </div>
      ) : null}
      <PanZoomStage width={graph.width} height={graph.height}>
        <svg className="layout-svg" viewBox={`0 0 ${graph.width} ${graph.height}`} width={graph.width} height={graph.height}>
          {graph.links.map((link) =>
            layout === "pedigree" ? (
              <path key={`${link.from}-${link.to}`} d={elbowPath(link)} className="layout-link is-elbow" />
            ) : (
              <line key={`${link.from}-${link.to}`} x1={link.x1} y1={link.y1} x2={link.x2} y2={link.y2} className="layout-link" />
            ),
          )}
          {graph.nodes.map((node) => {
            const selected = node.person.id === selectedId;
            if (layout === "pedigree") {
              return (
                <g
                  key={node.person.id}
                  className={`pedigree-card${selected ? " is-selected" : ""}`}
                  transform={`translate(${node.x - 94} ${node.y - 39})`}
                  onClick={(event) => {
                    event.stopPropagation();
                    onSelect(node.person);
                  }}
                >
                  <rect width="188" height="78" rx="12" fill="#fff" stroke={selected ? "#1f1e1c" : "#e5e0d5"} />
                  <rect width="6" height="78" rx="3" fill={colorForPerson(node.person)} />
                  <text x="18" y="30" className="pedigree-name">
                    {displayName(node.person).slice(0, 24)}
                  </text>
                  <text x="18" y="52" className="pedigree-years">
                    {lifespan(node.person)}
                  </text>
                  {isUncertain(node.person) ? <circle cx="172" cy="16" r="5" fill="#e2b84a" /> : null}
                </g>
              );
            }
            const r = node.generation === 1 ? 16 : node.generation <= 4 ? 9 : 6;
            return (
              <g
                key={node.person.id}
                className="layout-node"
                onPointerEnter={(event) => setHover({ person: node.person, x: event.clientX, y: event.clientY })}
                onPointerMove={(event) => setHover({ person: node.person, x: event.clientX, y: event.clientY })}
                onPointerLeave={() => setHover(null)}
                onClick={(event) => {
                  event.stopPropagation();
                  onSelect(node.person);
                }}
              >
                <circle
                  cx={node.x}
                  cy={node.y}
                  r={selected ? r + 3 : r}
                  fill={colorForPerson(node.person)}
                  stroke={selected ? "#1f1e1c" : inkForPerson(node.person)}
                  strokeWidth={selected ? 2 : 1}
                />
                {node.generation <= 3 || (layout === "cascade" && node.generation <= 5) ? (
                  <text x={node.x} y={node.y - r - 6} textAnchor="middle" className="layout-label">
                    {displayName(node.person).split(" ").slice(-1)[0]}
                  </text>
                ) : null}
              </g>
            );
          })}
        </svg>
      </PanZoomStage>
      {hover ? (
        <div className="fan-tooltip" style={{ left: hover.x + 14, top: hover.y + 14 }}>
          <strong>{displayName(hover.person)}</strong>
          <span>{lifespan(hover.person)}</span>
        </div>
      ) : null}
    </div>
  );
}
