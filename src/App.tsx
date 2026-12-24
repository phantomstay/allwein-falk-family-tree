import { useEffect, useMemo, useState } from "react";
import { AddModal } from "./components/AddModal";
import { BranchLegend } from "./components/BranchLegend";
import { DocumentViewer } from "./components/DocumentViewer";
import { GroupsDrawer } from "./components/GroupsDrawer";
import { PersonPanel } from "./components/PersonPanel";
import { SearchModal } from "./components/SearchModal";
import { cohortById, matchingPeople } from "./lib/cohorts";
import { emptyOverlay, loadOverlay, saveOverlay } from "./lib/store";
import { mergeOverlay, publicUrl, type SearchHit } from "./lib/family";
import { lineToRoot } from "./lib/lineage";
import type { Artifact, Dataset, FamilyOverlay, Person, TreeLayoutId, ViewId } from "./types";
import { LifespanView } from "./views/LifespanView";
import { PlacesView } from "./views/PlacesView";
import { RecordsView } from "./views/RecordsView";
import { TreeLayoutsView } from "./views/TreeLayoutsView";
import { TreeView } from "./views/TreeView";

const VIEWS: Array<{ id: ViewId; label: string }> = [
  { id: "fan", label: "Fan" },
  { id: "tree", label: "Tree" },
  { id: "time", label: "Time" },
  { id: "places", label: "Places" },
  { id: "records", label: "Records" },
];

const TREE_LAYOUTS: TreeLayoutId[] = ["radial", "pedigree", "cascade"];
const TREE_LAYOUT_LABELS: Record<TreeLayoutId, string> = {
  radial: "Radial",
  pedigree: "Pedigree",
  cascade: "Cascade",
};

const IMPORTED_KEY = "allwein-falk-imported-dataset-v1";

export default function App() {
  const [base, setBase] = useState<Dataset | null>(null);
  const [overlay, setOverlay] = useState<FamilyOverlay>(emptyOverlay);
  const [view, setView] = useState<ViewId>("fan");
  const [treeLayout, setTreeLayout] = useState<TreeLayoutId>("radial");
  const [personId, setPersonId] = useState<string | null>(null);
  const [artifactId, setArtifactId] = useState<string | null>(null);
  const [searchOpen, setSearchOpen] = useState(false);
  const [groupsOpen, setGroupsOpen] = useState(false);
  const [cohortId, setCohortId] = useState("everyone");
  const [addOpen, setAddOpen] = useState(false);
  const [focusToken, setFocusToken] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    setOverlay(loadOverlay());
    const imported = localStorage.getItem(IMPORTED_KEY);
    (imported ? Promise.resolve(JSON.parse(imported) as Dataset) : fetch(publicUrl("data/dataset.json")).then((response) => response.json() as Promise<Dataset>))
      .then(setBase)
      .catch(() => setError("The family record could not be loaded."));
  }, []);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setSearchOpen(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const dataset = useMemo(() => (base ? mergeOverlay(base, overlay) : null), [base, overlay]);
  const person = dataset?.people.find((item) => item.id === personId) ?? null;
  const cohort = cohortById(cohortId);
  const visibleIds = useMemo(() => {
    if (!dataset || cohort.id === "everyone") return null;
    return lineToRoot(
      dataset,
      matchingPeople(dataset, cohort).map((item) => item.id),
    );
  }, [cohort, dataset]);

  const persist = (next: FamilyOverlay) => {
    setOverlay(next);
    saveOverlay(next);
  };

  const selectPerson = (next: Person) => {
    setPersonId(next.id);
    setArtifactId(null);
  };

  const chooseHit = (hit: SearchHit) => {
    setSearchOpen(false);
    if (!dataset) return;
    if (hit.kind === "person") {
      setPersonId(hit.id);
      setFocusToken((value) => value + 1);
      return;
    }
    if (hit.kind === "source") {
      setView("records");
      const source = dataset.sources.find((item) => item.id === hit.id);
      const linked = source ? dataset.people.find((item) => item.sourceIds.includes(source.id)) : undefined;
      if (linked) setPersonId(linked.id);
      return;
    }
    if (hit.kind === "artifact") {
      setArtifactId(hit.id);
      return;
    }
    if (hit.kind === "place") {
      setView("places");
      return;
    }
    setView("time");
  };

  const cycleTree = () => {
    const index = TREE_LAYOUTS.indexOf(treeLayout);
    setTreeLayout(TREE_LAYOUTS[(index + 1) % TREE_LAYOUTS.length]);
  };

  if (error) return <div className="boot-state">{error}</div>;
  if (!dataset) return <div className="boot-state">Opening the family archive…</div>;

  return (
    <div className="app-shell">
      <header className="top-chrome">
        <div className="top-brand">Allwein & Falk · Family Tree</div>
        <nav className="top-tabs" aria-label="Views">
          {VIEWS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={view === item.id ? "is-active" : ""}
              onClick={() => {
                if (item.id === "tree" && view === "tree") cycleTree();
                setView(item.id);
              }}
            >
              {item.label}
            </button>
          ))}
          <button type="button" className={groupsOpen ? "is-active" : ""} onClick={() => setGroupsOpen((open) => !open)}>
            Groups
          </button>
          <button type="button" onClick={() => setSearchOpen(true)}>
            Search
          </button>
        </nav>
      </header>

      <div className="top-actions">
        <button type="button" className="add-btn" onClick={() => setAddOpen(true)} aria-label="Add to the family archive">
          +
        </button>
      </div>

      {view === "tree" ? (
        <div className="center-toggle tree-layout-toggle" role="tablist" aria-label="Tree layouts">
          {TREE_LAYOUTS.map((item) => (
            <button key={item} type="button" className={treeLayout === item ? "is-active" : ""} onClick={() => setTreeLayout(item)}>
              {TREE_LAYOUT_LABELS[item]}
            </button>
          ))}
        </div>
      ) : null}

      {cohort.id !== "everyone" ? (
        <div className="filter-pill">
          <span>
            {cohort.label} · {matchingPeople(dataset, cohort).length}
          </span>
          <button type="button" onClick={() => setCohortId("everyone")} aria-label="Clear group filter">
            Clear
          </button>
        </div>
      ) : null}

      <main className="stage">
        {view === "fan" ? (
          <TreeView dataset={dataset} selectedId={personId} focusToken={focusToken} visibleIds={visibleIds} onSelect={selectPerson} />
        ) : null}
        {view === "tree" ? (
          <TreeLayoutsView dataset={dataset} layout={treeLayout} selectedId={personId} visibleIds={visibleIds} onSelect={selectPerson} />
        ) : null}
        {view === "time" ? <LifespanView dataset={dataset} selectedId={personId} visibleIds={visibleIds} onSelect={selectPerson} /> : null}
        {view === "places" ? (
          <PlacesView dataset={dataset} visibleIds={visibleIds} selectedId={personId} onSelectPerson={selectPerson} />
        ) : null}
        {view === "records" ? <RecordsView dataset={dataset} visibleIds={visibleIds} onSelect={selectPerson} /> : null}
      </main>

      <BranchLegend />

      {groupsOpen ? (
        <GroupsDrawer
          dataset={dataset}
          activeId={cohort.id}
          onClose={() => setGroupsOpen(false)}
          onSelect={(id) => {
            setCohortId(id);
            setGroupsOpen(false);
          }}
        />
      ) : null}

      {person ? (
        <PersonPanel
          dataset={dataset}
          person={person}
          notes={overlay.notes}
          onClose={() => setPersonId(null)}
          onSelectPerson={selectPerson}
          onOpenArtifact={(id) => setArtifactId(id)}
          onShowInTree={() => {
            setView("fan");
            setFocusToken((value) => value + 1);
          }}
          onAddNote={(id, text) =>
            persist({
              ...overlay,
              notes: [...overlay.notes, { id: `note-${Date.now()}`, personId: id, text, createdAt: new Date().toISOString() }],
            })
          }
        />
      ) : null}

      {artifactId ? (
        <DocumentViewer
          dataset={dataset}
          artifactId={artifactId}
          onClose={() => setArtifactId(null)}
          onChange={setArtifactId}
          onSelectPerson={(next) => {
            setArtifactId(null);
            selectPerson(next);
          }}
        />
      ) : null}

      {searchOpen ? <SearchModal dataset={dataset} onClose={() => setSearchOpen(false)} onChoose={chooseHit} /> : null}
      {addOpen ? (
        <AddModal
          dataset={dataset}
          onClose={() => setAddOpen(false)}
          onAddPerson={(added) => persist({ ...overlay, people: [...overlay.people, added] })}
          onAddNote={(id, text) =>
            persist({
              ...overlay,
              notes: [...overlay.notes, { id: `note-${Date.now()}`, personId: id, text, createdAt: new Date().toISOString() }],
            })
          }
          onAddArtifact={(artifact: Artifact) => persist({ ...overlay, artifacts: [...overlay.artifacts, artifact] })}
          onImport={(imported) => {
            localStorage.setItem(IMPORTED_KEY, JSON.stringify(imported));
            setBase(imported);
            persist(emptyOverlay());
          }}
          onExport={() => {
            const blob = new Blob([JSON.stringify(dataset, null, 2)], { type: "application/json" });
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = "allwein-falk-family-tree.json";
            link.click();
            URL.revokeObjectURL(url);
          }}
          onReset={() => {
            localStorage.removeItem(IMPORTED_KEY);
            persist(emptyOverlay());
            fetch(publicUrl("data/dataset.json"))
              .then((response) => response.json() as Promise<Dataset>)
              .then(setBase)
              .catch(() => setError("The family record could not be loaded."));
            setAddOpen(false);
          }}
        />
      ) : null}
    </div>
  );
}
