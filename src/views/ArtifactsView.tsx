import { useMemo, useState } from "react";
import type { Artifact, Dataset } from "../types";
import { artifactImageSrc, isArtisticReconstruction, isHistoricalImage } from "../lib/family";

interface ArtifactsViewProps {
  dataset: Dataset;
  onOpen: (artifactId: string) => void;
}

type Filter = "all" | "scans" | "reconstruction" | "other";

export function ArtifactsView({ dataset, onOpen }: ArtifactsViewProps) {
  const [mode, setMode] = useState<"gallery" | "index">("gallery");
  const [filter, setFilter] = useState<Filter>("all");
  const [zoom, setZoom] = useState(1);
  const artifacts = useMemo(() => {
    return dataset.artifacts.filter((artifact) => {
      if (filter === "scans") return artifact.imageKind === "archival-scan" || artifact.type === "death-index" || artifact.type === "land-deed" || artifact.type === "ship-list" || artifact.type === "land-index" || artifact.type === "census" || artifact.type === "vital-record" || artifact.type === "marriage-record";
      if (filter === "reconstruction") return isArtisticReconstruction(artifact);
      if (filter === "other") return !artifact.localImagePath || (artifact.imageKind !== "archival-scan" && !isArtisticReconstruction(artifact));
      return true;
    });
  }, [dataset.artifacts, filter]);

  return (
    <div className="artifacts-view">
      <div className="center-toggle artifacts-toggle" role="tablist" aria-label="Artifact layout">
        <button type="button" className={mode === "gallery" ? "is-active" : ""} onClick={() => setMode("gallery")}>
          Gallery
        </button>
        <button type="button" className={mode === "index" ? "is-active" : ""} onClick={() => setMode("index")}>
          Index
        </button>
        <span className="toggle-split" />
        {(
          [
            ["all", "All"],
            ["scans", "Primary scans"],
            ["reconstruction", "Reconstruction"],
            ["other", "Other"],
          ] as const
        ).map(([id, label]) => (
          <button key={id} type="button" className={filter === id ? "is-active" : ""} onClick={() => setFilter(id)}>
            {label}
          </button>
        ))}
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
                  <td>{isArtisticReconstruction(artifact) ? "artistic reconstruction" : artifact.type}</td>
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
  const reconstruction = isArtisticReconstruction(artifact);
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
      {reconstruction ? <span className="recon-chip on-card">Artistic reconstruction — not a photograph</span> : null}
      {artifact.imageKind === "archival-scan" ? <span className="scan-chip">Primary-source scan</span> : null}
      {isHistoricalImage(artifact) ? <span className="history-chip on-card">Period image</span> : null}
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
