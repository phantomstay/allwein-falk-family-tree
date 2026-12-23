import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ConfidenceBadge } from "../components/ConfidenceBadge";
import type { Artifact, Dataset, Person, ResearchGap } from "../types";
import { artifactImageSrc, bioParagraphs, isArtisticReconstruction, isMustRead, lifespan, relationshipsFor, safeHttpUrl } from "../lib/family";
import { artifactIdsForLabel, parseSummary, type Footnote } from "../lib/summary";

interface SummaryViewProps {
  dataset: Dataset;
  markdown: string;
  onOpenArtifact: (artifactId: string) => void;
  onSelectPerson: (person: Person) => void;
}

export function SummaryView({ dataset, markdown, onOpenArtifact, onSelectPerson }: SummaryViewProps) {
  const parsed = useMemo(() => parseSummary(markdown), [markdown]);
  const scroller = useRef<HTMLDivElement>(null);
  const [progress, setProgress] = useState(0);
  const [activeNote, setActiveNote] = useState<string | null>(null);

  useEffect(() => {
    const node = scroller.current;
    if (!node) return;
    const onScroll = () => {
      const max = node.scrollHeight - node.clientHeight;
      setProgress(max <= 0 ? 0 : node.scrollTop / max);
    };
    node.addEventListener("scroll", onScroll);
    onScroll();
    return () => node.removeEventListener("scroll", onScroll);
  }, []);

  const downloadMarkdown = () => {
    const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "allwein-falk-family-history.md";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="summary-view" ref={scroller}>
      <div className="scroll-ruler" aria-hidden="true">
        {Array.from({ length: 28 }, (_, index) => (
          <span key={index} className={index / 27 <= progress ? "is-passed" : ""} />
        ))}
        <i style={{ top: `${progress * 100}%` }} />
      </div>
      <article className="book">
        {parsed.blocks.map((block, index) => {
          if (block.type === "title") return <h1 key={index}>{block.text}</h1>;
          if (block.type === "chapter") return <h2 key={index}>{block.text}</h2>;
          if (block.type === "heading") return <h3 key={index}>{block.text}</h3>;
          if (block.type === "rule") return <hr key={index} />;
          if (block.type === "list") {
            return (
              <ul key={index}>
                {block.items.map((item) => (
                  <li key={item}>
                    <Inline text={item} footnotes={parsed.footnotes} activeNote={activeNote} onNote={setActiveNote} />
                  </li>
                ))}
              </ul>
            );
          }
          if (block.type === "paragraph") {
            return (
              <p key={index}>
                <Inline text={block.text} footnotes={parsed.footnotes} activeNote={activeNote} onNote={setActiveNote} />
              </p>
            );
          }
          if (block.type === "artifact") {
            const ids = artifactIdsForLabel(block.label);
            const artifacts = ids
              .map((id) => dataset.artifacts.find((artifact) => artifact.id === id))
              .filter((artifact): artifact is Artifact => Boolean(artifact));
            return (
              <figure key={index} className="book-figure">
                {artifacts.map((artifact) => {
                  const src = artifactImageSrc(artifact);
                  return (
                    <button key={artifact.id} type="button" onClick={() => onOpenArtifact(artifact.id)}>
                      {src ? <img src={src} alt={artifact.title} /> : <span className="paper-preview compact">{artifact.originalText || artifact.summary}</span>}
                      {isArtisticReconstruction(artifact) ? (
                        <span className="recon-chip on-card">Artistic reconstruction — not an archival scan or photograph</span>
                      ) : null}
                      <figcaption>
                        {artifact.title}
                        {artifact.archiveCitation ? ` — ${artifact.archiveCitation}` : ""}
                      </figcaption>
                    </button>
                  );
                })}
                {artifacts.length === 0 ? <figcaption>{block.label}</figcaption> : null}
              </figure>
            );
          }
          return (
            <section key={index} className="notes-block">
              <h2>Notes</h2>
              <ol>
                {block.notes.map((note) => (
                  <li key={note.id} id={`note-${note.id}`}>
                    <Inline text={note.text} footnotes={parsed.footnotes} activeNote={activeNote} onNote={setActiveNote} />
                  </li>
                ))}
              </ol>
            </section>
          );
        })}
        <section className="ancestor-stories">
          <h2>Ancestor Stories</h2>
          <p>Every non-living ancestor has a headline, a narrative story, sourced facts, and an honest note of what is still unknown. Open a name to read the same story in the profile.</p>
          {[...dataset.people]
            .filter((person) => person.story || person.headline)
            .sort((a, b) => (a.ahnenNumber ?? 9999) - (b.ahnenNumber ?? 9999) || a.name.localeCompare(b.name))
            .map((person) => (
              <article key={person.id} className="ancestor-story" id={`story-${person.id}`}>
                <div className="ancestor-heading">
                  <button type="button" onClick={() => onSelectPerson(person)}>
                    {person.name}
                  </button>
                  <ConfidenceBadge person={person} />
                  {isMustRead(person) ? <span className="badge must-read">Must-read story</span> : null}
                </div>
                <span className="ancestor-meta">
                  {relationshipsFor(person).join(" · ")} · {lifespan(person)}
                </span>
                {person.headline ? <h3>{person.headline}</h3> : null}
                {bioParagraphs(person.story || person.bio).map((paragraph) => (
                  <p key={paragraph}>{paragraph}</p>
                ))}
                {person.newFacts && person.newFacts.length > 0 ? (
                  <ul className="fact-list chronicle-facts">
                    {person.newFacts.map((item) => (
                      <li key={item.fact}>
                        <span className={`certainty-chip certainty-${item.certainty}`}>{item.certainty}</span>
                        <p>{item.fact}</p>
                        <em>{item.source}</em>
                      </li>
                    ))}
                  </ul>
                ) : null}
                {person.remainingMystery && !/^none\b/i.test(person.remainingMystery.trim()) ? (
                  <p className="mystery-line">
                    <strong>Still open. </strong>
                    {person.remainingMystery}
                  </p>
                ) : null}
              </article>
            ))}
        </section>
        <section className="ancestors-list">
          <h2>Ancestors</h2>
          <p>Each ancestor is listed with the confidence of the saved link. An amber mark means the link is not fully verified. Open a name to read that person's story.</p>
          <ol>
            {[...dataset.people]
              .sort((a, b) => (a.ahnenNumber ?? 9999) - (b.ahnenNumber ?? 9999) || a.name.localeCompare(b.name))
              .map((person) => (
                <li key={person.id}>
                  <div className="ancestor-heading">
                    <button type="button" onClick={() => onSelectPerson(person)}>
                      {person.name}
                    </button>
                    <ConfidenceBadge person={person} />
                    {isMustRead(person) ? <span className="badge must-read">Must-read story</span> : null}
                  </div>
                  <span className="ancestor-meta">
                    {relationshipsFor(person).join(" · ")} · {lifespan(person)}
                  </span>
                  {person.headline ? <em className="ancestor-headline">{person.headline}</em> : null}
                </li>
              ))}
          </ol>
        </section>
        <section className="gaps-callout">
          <h2>Open Research Questions</h2>
          <p>These are the points the saved record still leaves open. Nothing here has been filled in by guesswork.</p>
          <ol>
            {dataset.gapsToConfirm.map((gap: ResearchGap) => (
              <li key={gap.question}>
                <strong>{gap.question}</strong>
                <span>{gap.branch}</span>
                <p>{gap.context}</p>
              </li>
            ))}
          </ol>
        </section>
      </article>
      <div className="context-pill download-pill">
        <button type="button" onClick={() => window.print()}>
          Print PDF
        </button>
        <button type="button" onClick={downloadMarkdown}>
          Download
        </button>
      </div>
    </div>
  );
}

function Inline({
  text,
  footnotes,
  activeNote,
  onNote,
}: {
  text: string;
  footnotes: Footnote[];
  activeNote: string | null;
  onNote: (id: string | null) => void;
}) {
  const nodes: ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|\*[^*]+\*|\[\^\d+\]|https?:\/\/[^\s)]+)/g;
  let last = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = pattern.exec(text))) {
    if (match.index > last) nodes.push(text.slice(last, match.index));
    const token = match[0];
    if (token.startsWith("**")) nodes.push(<strong key={key}>{token.slice(2, -2)}</strong>);
    else if (token.startsWith("[^")) {
      const id = token.slice(2, -1);
      const note = footnotes.find((item) => item.id === id);
      nodes.push(
        <button
          key={key}
          type="button"
          className="footnote-ref"
          title={note?.text}
          onClick={() => onNote(activeNote === id ? null : id)}
        >
          {id}
        </button>,
      );
      if (activeNote === id && note) nodes.push(<span key={`${key}-note`} className="footnote-pop">{note.text}</span>);
    } else if (token.startsWith("http")) {
      const href = safeHttpUrl(token);
      nodes.push(
        href ? (
          <a key={key} href={href} target="_blank" rel="noreferrer">
            {token}
          </a>
        ) : (
          token
        ),
      );
    } else nodes.push(<em key={key}>{token.slice(1, -1)}</em>);
    key += 1;
    last = match.index + token.length;
  }
  if (last < text.length) nodes.push(text.slice(last));
  return <>{nodes}</>;
}
