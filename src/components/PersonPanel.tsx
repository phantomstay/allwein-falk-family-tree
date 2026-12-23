import { useEffect, useMemo, useRef, useState } from "react";
import { ConfidenceBadge } from "./ConfidenceBadge";
import type { Dataset, PersonalNote, Person } from "../types";
import {
  artifactImageSrc,
  artifactsForPerson,
  bioParagraphs,
  childrenOf,
  initials,
  isArtisticReconstruction,
  isHistoricalImage,
  isMustRead,
  isSharedAncestor,
  sharedAncestorLabel,
  lifespan,
  personById,
  relationshipsFor,
  safeHttpUrl,
} from "../lib/family";

type Tab = "story" | "family" | "sources" | "notes";

interface PersonPanelProps {
  dataset: Dataset;
  person: Person;
  notes: PersonalNote[];
  onClose: () => void;
  onSelectPerson: (person: Person) => void;
  onOpenArtifact: (artifactId: string) => void;
  onShowInTree: () => void;
  onAddNote: (personId: string, text: string) => void;
}

export function PersonPanel({
  dataset,
  person,
  notes,
  onClose,
  onSelectPerson,
  onOpenArtifact,
  onShowInTree,
  onAddNote,
}: PersonPanelProps) {
  const [tab, setTab] = useState<Tab>("story");
  const [draft, setDraft] = useState("");
  const [eventsOpen, setEventsOpen] = useState(false);
  const panelRef = useRef<HTMLElement>(null);

  useEffect(() => {
    setTab("story");
    setEventsOpen(false);
    panelRef.current?.scrollTo({ top: 0 });
  }, [person.id]);
  const artifacts = useMemo(() => artifactsForPerson(dataset, person), [dataset, person]);
  const parents = person.parentIds.map((id) => personById(dataset, id)).filter((item): item is Person => Boolean(item));
  const spouses = person.spouseIds.map((id) => personById(dataset, id)).filter((item): item is Person => Boolean(item));
  const children = childrenOf(dataset, person.id);
  const sources = dataset.sources.filter((source) => person.sourceIds.includes(source.id));
  const personal = notes.filter((note) => note.personId === person.id);
  const visibleEvents = eventsOpen ? person.lifeEvents : person.lifeEvents.slice(0, 3);

  return (
    <aside ref={panelRef} className="side-panel person-panel" aria-label={person.name}>
      <div className="panel-toolbar">
        <button type="button" className="icon-btn" onClick={onClose} aria-label="Close person panel">
          ×
        </button>
      </div>
      <div className="person-hero">
        <div className="avatar">{initials(person.name)}</div>
        <div>
          <h2>
            <span className="person-name">{person.name}</span>
            <ConfidenceBadge person={person} />
          </h2>
          <p className="person-rel">
            {relationshipsFor(person).join(" · ")}
            {person.ahnenNumbers?.length ? ` · Ahnentafel ${person.ahnenNumbers.join(" & ")}` : ""}
          </p>
          {person.headline ? <p className="person-headline">{person.headline}</p> : null}
          <p className="person-life">
            {lifespan(person)}
            {person.birthPlace ? ` · ${person.birthPlace}` : ""}
          </p>
        </div>
      </div>
      <div className="badge-row">
        {person.confidence === "verified" ? <span className="badge">Verified</span> : null}
        {person.familyAdded ? <span className="badge">Family addition</span> : null}
        {isMustRead(person) ? <span className="badge must-read">Must-read story</span> : null}
        {isSharedAncestor(person) ? <span className="badge shared">{sharedAncestorLabel(person)}</span> : null}
        {person.living ? <span className="badge">Living</span> : null}
      </div>
      {isMustRead(person) && person.mustReadReason ? <p className="must-read-reason">{person.mustReadReason}</p> : null}
      <dl className="fact-grid">
        <div>
          <dt>Birth</dt>
          <dd>
            {person.birthDate ?? "Unknown"}
            {person.birthPlace ? ` · ${person.birthPlace}` : ""}
          </dd>
        </div>
        <div>
          <dt>Death</dt>
          <dd>
            {person.deathDate ?? (person.living ? "Living" : "Unknown")}
            {person.deathPlace ? ` · ${person.deathPlace}` : ""}
          </dd>
        </div>
      </dl>
      <div className="panel-actions">
        <button type="button" className="solid-btn" onClick={onShowInTree}>
          Show in tree
        </button>
      </div>
      <div className="tabs" role="tablist">
        {(["story", "family", "sources", "notes"] as const).map((item) => (
          <button key={item} type="button" role="tab" className={tab === item ? "is-active" : ""} onClick={() => setTab(item)}>
            {item[0].toUpperCase() + item.slice(1)}
          </button>
        ))}
      </div>

      {tab === "story" ? (
        <div className="panel-body">
          {person.story || person.bio ? (
            <div className="bio-story">
              {bioParagraphs(person.story || person.bio).map((paragraph) => (
                <p key={paragraph} className="bio">
                  {paragraph}
                </p>
              ))}
            </div>
          ) : (
            <p className="bio">No biography is recorded for this person.</p>
          )}
          {person.newFacts && person.newFacts.length > 0 ? (
            <section>
              <div className="section-head">
                <h3>Sourced facts</h3>
                <span>{person.newFacts.length}</span>
              </div>
              <ul className="fact-list">
                {person.newFacts.map((item) => {
                  const href = safeHttpUrl(item.url);
                  return (
                    <li key={item.fact}>
                      <span className={`certainty-chip certainty-${item.certainty}`}>{item.certainty}</span>
                      <p>{item.fact}</p>
                      <em>
                        {item.source}
                        {href ? (
                          <>
                            {" · "}
                            <a href={href} target="_blank" rel="noreferrer">
                              Open source
                            </a>
                          </>
                        ) : null}
                      </em>
                    </li>
                  );
                })}
              </ul>
            </section>
          ) : null}
          {person.remainingMystery && !/^none\b/i.test(person.remainingMystery.trim()) ? (
            <section className="mystery-callout">
              <h3>Still open</h3>
              <p>{person.remainingMystery}</p>
            </section>
          ) : null}
          {artifacts.length > 0 ? (
            <section>
              <div className="section-head">
                <h3>Primary sources & artifacts</h3>
                <span>{artifacts.length}</span>
              </div>
              {artifacts.some((artifact) => isHistoricalImage(artifact) && artifactImageSrc(artifact)) ? (
                <div className="profile-paintings">
                  {artifacts
                    .filter((artifact) => isHistoricalImage(artifact) && artifactImageSrc(artifact))
                    .map((artifact) => {
                      const src = artifactImageSrc(artifact);
                      return (
                        <button
                          key={artifact.id}
                          type="button"
                          className="profile-painting"
                          onClick={() => onOpenArtifact(artifact.id)}
                        >
                          {src ? <img src={src} alt={artifact.title} /> : null}
                          <span className="history-chip">Period image</span>
                          <strong>{artifact.title}</strong>
                          {artifact.summary ? <p>{artifact.summary}</p> : null}
                          {artifact.archiveCitation ? <em>{artifact.archiveCitation}</em> : null}
                        </button>
                      );
                    })}
                </div>
              ) : null}
              {artifacts.some((artifact) => !isHistoricalImage(artifact) || !artifactImageSrc(artifact)) ? (
                <div className="thumb-row">
                  {artifacts
                    .filter((artifact) => !isHistoricalImage(artifact) || !artifactImageSrc(artifact))
                    .map((artifact) => {
                      const src = artifactImageSrc(artifact);
                      return (
                        <button key={artifact.id} type="button" className="thumb" onClick={() => onOpenArtifact(artifact.id)}>
                          {src ? <img src={src} alt="" /> : <span className="thumb-doc">{artifact.type}</span>}
                          {isArtisticReconstruction(artifact) ? <span className="recon-chip">Artistic reconstruction</span> : null}
                          <em>{artifact.title}</em>
                        </button>
                      );
                    })}
                </div>
              ) : null}
            </section>
          ) : null}
          <section>
            <div className="section-head">
              <h3>Life events</h3>
              {person.lifeEvents.length > 3 ? (
                <button type="button" className="text-btn" onClick={() => setEventsOpen((open) => !open)}>
                  {eventsOpen ? "Show less" : "Show all"}
                </button>
              ) : null}
            </div>
            {visibleEvents.length === 0 ? <p className="muted">No life events are recorded.</p> : null}
            <ol className="event-list">
              {visibleEvents.map((event) => (
                <li key={`${event.title}-${event.date}`}>
                  <strong>{event.title}</strong>
                  <span>
                    {event.date}
                    {event.place ? ` · ${event.place}` : ""}
                  </span>
                  <p>{event.description}</p>
                </li>
              ))}
            </ol>
          </section>
        </div>
      ) : null}

      {tab === "family" ? (
        <div className="panel-body">
          <FamilyGroup title="Parents" people={parents} onSelect={onSelectPerson} />
          <FamilyGroup title="Spouses" people={spouses} onSelect={onSelectPerson} />
          <FamilyGroup title="Children" people={children} onSelect={onSelectPerson} />
        </div>
      ) : null}

      {tab === "sources" ? (
        <div className="panel-body">
          {sources.length === 0 ? <p className="muted">No sources are linked.</p> : null}
          <ul className="source-list">
            {sources.map((source) => {
              const href = safeHttpUrl(source.url);
              return (
                <li key={source.id}>
                  <strong>{source.title}</strong>
                  <p>{source.citation}</p>
                  {href ? (
                    <a href={href} target="_blank" rel="noreferrer">
                      Open source
                    </a>
                  ) : (
                    <span className="muted">Family-provided record</span>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      ) : null}

      {tab === "notes" ? (
        <div className="panel-body">
          <h3>Research notes</h3>
          <p className="bio">{person.notes || "No research note is recorded."}</p>
          <h3>Family notes</h3>
          {personal.length === 0 ? <p className="muted">No family notes yet.</p> : null}
          <ul className="note-list">
            {personal.map((note) => (
              <li key={note.id}>
                <p>{note.text}</p>
                <span>{new Date(note.createdAt).toLocaleString()}</span>
              </li>
            ))}
          </ul>
          <form
            className="note-form"
            onSubmit={(event) => {
              event.preventDefault();
              const text = draft.trim();
              if (!text) return;
              onAddNote(person.id, text);
              setDraft("");
            }}
          >
            <textarea value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Add a family note" rows={3} />
            <button type="submit" className="solid-btn">
              Save note
            </button>
          </form>
        </div>
      ) : null}
    </aside>
  );
}

function FamilyGroup({
  title,
  people,
  onSelect,
}: {
  title: string;
  people: Person[];
  onSelect: (person: Person) => void;
}) {
  return (
    <section>
      <h3>{title}</h3>
      {people.length === 0 ? <p className="muted">None recorded.</p> : null}
      <div className="family-list">
        {people.map((person) => (
          <button key={person.id} type="button" onClick={() => onSelect(person)}>
            <span className="avatar small">{initials(person.name)}</span>
            <span>
              <strong>{person.name}</strong>
              <em>{lifespan(person)}</em>
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
