import { useMemo, useState } from "react";
import type { Artifact, Dataset } from "../types";
import { artifactImageSrc } from "../lib/family";

interface ArtifactsViewProps {
  dataset: Dataset;
  onOpen: (artifactId: string) => void;
}

export function ArtifactsView({ dataset, onOpen }: ArtifactsViewProps) {
  const [mode, setMode] = useState<"gallery" | "index">("gallery");
  const [zoom, setZoom] = useState(1);
  const artifacts = dataset.artifacts;

  return (
    <div className="artifacts-view">
      <div className="center-toggle" role="tablist" aria-label="Artifact layout">
        <button type="button" className={mode === "gallery" ? "is-active" : ""} onClick={() => setMode("gallery")}>
          Gallery
        </button>
        <button type="button" className={mode === "index" ? "is-active" : ""} onClick={() => setMode("index")}>
          Index
        </button>
      </div>
      {mode === "gallery" ? (
        <div className="artifact-gallery" style={{ ["--gallery-scale" as string]: String(zoom) }}>
          {artifacts.map((artifact) => (
            <ArtifactCard key={artifact.id} artifact={artifact} onOpen={onOpen} />
          ))}
        </div>
      ) : (
        <div className="artifact-index">
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Type</th>
                <th>Date</th>
                <th>Place</th>
                <th>People</th>
              </tr>
            </thead>
            <tbody>
              {artifacts.map((artifact) => (
                <tr key={artifact.id}>
                  <td>
                    <button type="button" onClick={() => onOpen(artifact.id)}>
                      {artifact.title}
                    </button>
                  </td>
                  <td>{artifact.type}</td>
                  <td>{artifact.date ?? "—"}</td>
                  <td>{artifact.location ?? "—"}</td>
                  <td>{artifact.personIds.length}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="context-pill">
        <button type="button" onClick={() => setZoom((value) => Math.max(0.7, value - 0.1))} aria-label="Zoom out">
          −
        </button>
        <span className="zoom-readout">{Math.round(zoom * 100)}%</span>
        <button type="button" onClick={() => setZoom((value) => Math.min(1.4, value + 0.1))} aria-label="Zoom in">
          +
        </button>
      </div>
    </div>
  );
}

function ArtifactCard({ artifact, onOpen }: { artifact: Artifact; onOpen: (id: string) => void }) {
  const src = artifactImageSrc(artifact);
  const excerpt = useMemo(() => (artifact.originalText || artifact.summary || "").slice(0, 280), [artifact]);
  return (
    <button type="button" className={src ? "artifact-card is-image" : "artifact-card"} onClick={() => onOpen(artifact.id)}>
      {src ? (
        <img src={src} alt={artifact.title} />
      ) : (
        <span className="paper-preview">
          <em>{artifact.type}</em>
          <strong>{artifact.title}</strong>
          <span>{excerpt}</span>
        </span>
      )}
      <span className="artifact-meta">
        <strong>{artifact.title}</strong>
        <em>
          {artifact.date ?? "Undated"}
          {artifact.location ? ` · ${artifact.location}` : ""}
        </em>
      </span>
    </button>
  );
}
