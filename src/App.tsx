import { useEffect, useMemo, useState } from "react";
import { AddModal } from "./components/AddModal";
import { DocumentViewer } from "./components/DocumentViewer";
import { PersonPanel } from "./components/PersonPanel";
import { SearchModal } from "./components/SearchModal";
import { emptyOverlay, loadOverlay, saveOverlay } from "./lib/store";
import { mergeOverlay, publicUrl, type SearchHit } from "./lib/family";
import type { Artifact, Dataset, FamilyOverlay, Person, ViewId } from "./types";
import { ArtifactsView } from "./views/ArtifactsView";
import { PlacesView } from "./views/PlacesView";
import { SummaryView } from "./views/SummaryView";
import { TimelineView } from "./views/TimelineView";
import { TreeView } from "./views/TreeView";

const VIEWS: Array<{ id: ViewId; label: string }> = [
  { id: "tree", label: "Tree" },
  { id: "artifacts", label: "Artifacts" },
  { id: "timeline", label: "Timeline" },
  { id: "places", label: "Places" },
  { id: "summary", label: "Chronicle" },
];

const IMPORTED_KEY = "allwein-falk-imported-dataset-v1";

export default function App() {
  const [base, setBase] = useState<Dataset | null>(null);
  const [markdown, setMarkdown] = useState("");
  const [overlay, setOverlay] = useState<FamilyOverlay>(emptyOverlay);
  const [view, setView] = useState<ViewId>("tree");
  const [personId, setPersonId] = useState<string | null>(null);
  const [artifactId, setArtifactId] = useState<string | null>(null);
  const [searchOpen, setSearchOpen] = useState(false);
  const [addOpen, setAddOpen] = useState(false);
  const [focusToken, setFocusToken] = useState(0);
  const [placeId, setPlaceId] = useState<string | null>(null);
  const [timelineId, setTimelineId] = useState<string | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setOverlay(loadOverlay());
    const imported = localStorage.getItem(IMPORTED_KEY);
    Promise.all([
      imported ? Promise.resolve(JSON.parse(imported) as Dataset) : fetch(publicUrl("data/dataset.json")).then((response) => response.json() as Promise<Dataset>),
      fetch(publicUrl("data/summary.md")).then((response) => response.text()),
    ])
      .then(([dataset, summary]) => {
        setBase(dataset);
        setMarkdown(summary);
      })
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
    if (hit.kind === "person") {
      setView("tree");
      setPersonId(hit.id);
      setFocusToken((value) => value + 1);
    } else if (hit.kind === "artifact") {
      setView("artifacts");
      setArtifactId(hit.id);
    } else if (hit.kind === "place") {
      setView("places");
      setPlaceId(hit.id);
    } else {
      setView("timeline");
      setTimelineId(hit.id);
    }
  };

  if (error) return <div className="boot-state">{error}</div>;
  if (!dataset) return <div className="boot-state">Opening the family archive…</div>;

  return (
    <div className="app-shell">
      <header className="top-brand">Allwein & Falk · Family Chronicle</header>
      <div className="top-actions">
        <button type="button" className="search-btn" onClick={() => setSearchOpen(true)}>
          Search <kbd>⌘K</kbd>
        </button>
        <button type="button" className="add-btn" onClick={() => setAddOpen(true)} aria-label="Add to the family archive">
          +
        </button>
      </div>

      <main className="stage">
        {view === "tree" ? (
          <TreeView dataset={dataset} selectedId={personId} focusToken={focusToken} onSelect={selectPerson} />
        ) : null}
        {view === "artifacts" ? <ArtifactsView dataset={dataset} onOpen={setArtifactId} /> : null}
        {view === "timeline" ? (
          <TimelineView
            dataset={dataset}
            focusId={timelineId}
            onOpenArtifact={setArtifactId}
            onSelectPerson={selectPerson}
          />
        ) : null}
        {view === "places" ? (
          <PlacesView
            dataset={dataset}
            focusPlaceId={placeId}
            onSelectPerson={selectPerson}
            onOpenEvent={(eventId) => {
              setView("timeline");
              setTimelineId(eventId);
            }}
          />
        ) : null}
        {view === "summary" ? (
          <SummaryView dataset={dataset} markdown={markdown} onOpenArtifact={setArtifactId} onSelectPerson={selectPerson} />
        ) : null}
      </main>

      <nav className="view-nav" aria-label="Views">
        {VIEWS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={view === item.id ? "is-active" : ""}
            onClick={() => {
              setView(item.id);
              setPersonId(null);
            }}
          >
            {item.label}
          </button>
        ))}
      </nav>

      {person ? (
        <PersonPanel
          dataset={dataset}
          person={person}
          notes={overlay.notes}
          onClose={() => setPersonId(null)}
          onSelectPerson={selectPerson}
          onOpenArtifact={(id) => setArtifactId(id)}
          onShowInTree={() => {
            setView("tree");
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
