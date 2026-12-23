import { useEffect, useMemo, useState } from "react";
import type { Dataset, Person } from "../types";
import { artifactImageSrc, initials, personById } from "../lib/family";

interface TimelineViewProps {
  dataset: Dataset;
  focusId: string | null;
  onOpenArtifact: (artifactId: string) => void;
  onSelectPerson: (person: Person) => void;
}

export function TimelineView({ dataset, focusId, onOpenArtifact, onSelectPerson }: TimelineViewProps) {
  const [mode, setMode] = useState<"stories" | "all">("stories");

  useEffect(() => {
    if (!focusId) return;
    const entry = dataset.timeline.find((item) => item.id === focusId);
    if (entry && entry.category !== "story") setMode("all");
    const node = document.getElementById(`timeline-${focusId}`);
    node?.scrollIntoView({ block: "center" });
  }, [focusId, dataset.timeline]);
  const [zoom, setZoom] = useState(1);
  const entries = useMemo(() => {
    const list = mode === "stories" ? dataset.timeline.filter((entry) => entry.category === "story") : dataset.timeline;
    return [...list].sort((a, b) => a.year - b.year || a.id.localeCompare(b.id));
  }, [dataset.timeline, mode]);

  return (
    <div className="timeline-view" style={{ ["--timeline-scale" as string]: String(zoom) }}>
      <div className="center-toggle" role="tablist" aria-label="Timeline filter">
        <button type="button" className={mode === "stories" ? "is-active" : ""} onClick={() => setMode("stories")}>
          Stories
        </button>
        <button type="button" className={mode === "all" ? "is-active" : ""} onClick={() => setMode("all")}>
          All events
        </button>
      </div>
      <div className="timeline-list">
        {entries.map((entry) => {
          const place = dataset.places.find((item) => item.id === entry.placeId);
          const artifacts = entry.artifactIds
            .map((id) => dataset.artifacts.find((artifact) => artifact.id === id))
            .filter((artifact): artifact is NonNullable<typeof artifact> => Boolean(artifact));
          const people = entry.personIds
            .map((id) => personById(dataset, id))
            .filter((person): person is Person => Boolean(person));
          return (
            <article key={entry.id} id={`timeline-${entry.id}`} className={focusId === entry.id ? "timeline-row is-focus" : "timeline-row"}>
              <div className="year-rail">
                <span>{entry.year}</span>
              </div>
              <div className="timeline-card">
                {artifacts[0] ? (
                  <button type="button" className="timeline-thumb" onClick={() => onOpenArtifact(artifacts[0].id)}>
                    {artifactImageSrc(artifacts[0]) ? (
                      <img src={artifactImageSrc(artifacts[0]) ?? ""} alt="" />
                    ) : (
                      <span>{artifacts[0].type}</span>
                    )}
                  </button>
                ) : null}
                <div>
                  <p className="eyebrow">{entry.dateDisplay}</p>
                  <h2>{entry.title}</h2>
                  <p>{entry.narrative || entry.summary}</p>
                  <div className="pill-row">
                    {place ? <span className="place-badge">{place.name}</span> : null}
                    {artifacts.slice(1).map((artifact) => (
                      <button key={artifact.id} type="button" className="person-pill" onClick={() => onOpenArtifact(artifact.id)}>
                        {artifact.title}
                      </button>
                    ))}
                    {people.map((person) => (
                      <button key={person.id} type="button" className="person-pill" onClick={() => onSelectPerson(person)}>
                        <span className="avatar tiny">{initials(person.name)}</span>
                        {person.name}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </article>
          );
        })}
      </div>
      <div className="context-pill">
        <button type="button" onClick={() => setZoom((value) => Math.max(0.85, value - 0.05))} aria-label="Zoom out">
          −
        </button>
        <span className="zoom-readout">{Math.round(zoom * 100)}%</span>
        <button type="button" onClick={() => setZoom((value) => Math.min(1.25, value + 0.05))} aria-label="Zoom in">
          +
        </button>
      </div>
    </div>
  );
}
