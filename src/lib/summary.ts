export interface Footnote {
  id: string;
  text: string;
}

export type SummaryBlock =
  | { type: "title"; text: string }
  | { type: "chapter"; text: string }
  | { type: "heading"; text: string }
  | { type: "paragraph"; text: string }
  | { type: "list"; items: string[] }
  | { type: "rule" }
  | { type: "artifact"; label: string }
  | { type: "notes"; notes: Footnote[] };

export function parseSummary(markdown: string): { blocks: SummaryBlock[]; footnotes: Footnote[] } {
  const footnotes: Footnote[] = [];
  const notePattern = /^\[\^(\d+)\]:\s*(.*)$/;
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const body: string[] = [];
  let inNotes = false;

  for (const line of lines) {
    if (/^## Notes\s*$/.test(line)) {
      inNotes = true;
      continue;
    }
    if (inNotes) {
      const match = line.match(notePattern);
      if (match) footnotes.push({ id: match[1], text: match[2] });
      else if (footnotes.length > 0 && line.trim()) {
        footnotes[footnotes.length - 1].text += ` ${line.trim()}`;
      }
      continue;
    }
    body.push(line);
  }

  const blocks: SummaryBlock[] = [];
  let paragraph: string[] = [];
  let list: string[] = [];

  const flushParagraph = () => {
    if (paragraph.length === 0) return;
    const text = paragraph.join(" ").trim();
    paragraph = [];
    if (!text) return;
    const marker = /\*\[See artifacts?:\s*([^\]]+)\]\*/g;
    let cursor = 0;
    let found = false;
    let match: RegExpExecArray | null;
    while ((match = marker.exec(text))) {
      found = true;
      const before = text.slice(cursor, match.index).trim();
      if (before) blocks.push({ type: "paragraph", text: before });
      blocks.push({ type: "artifact", label: match[1].replace(/\.$/, "").trim() });
      cursor = match.index + match[0].length;
    }
    if (!found) {
      blocks.push({ type: "paragraph", text });
      return;
    }
    const rest = text.slice(cursor).trim();
    if (rest) blocks.push({ type: "paragraph", text: rest });
  };

  const flushList = () => {
    if (list.length === 0) return;
    blocks.push({ type: "list", items: list });
    list = [];
  };

  for (const line of body) {
    if (!line.trim()) {
      flushParagraph();
      flushList();
      continue;
    }
    if (line.startsWith("# ")) {
      flushParagraph();
      flushList();
      blocks.push({ type: "title", text: line.slice(2).trim() });
      continue;
    }
    if (line.startsWith("## ")) {
      flushParagraph();
      flushList();
      blocks.push({ type: "chapter", text: line.slice(3).trim() });
      continue;
    }
    if (line.startsWith("### ")) {
      flushParagraph();
      flushList();
      blocks.push({ type: "heading", text: line.slice(4).trim() });
      continue;
    }
    if (/^---+$/.test(line.trim())) {
      flushParagraph();
      flushList();
      blocks.push({ type: "rule" });
      continue;
    }
    if (line.startsWith("- ")) {
      flushParagraph();
      list.push(line.slice(2).trim());
      continue;
    }
    flushList();
    paragraph.push(line.trim());
  }
  flushParagraph();
  flushList();
  if (footnotes.length > 0) blocks.push({ type: "notes", notes: footnotes });
  return { blocks, footnotes };
}

export function artifactIdsForLabel(label: string): string[] {
  const text = label.toLowerCase();
  const ids: string[] = [];
  const rules: Array<[RegExp, string]> = [
    [/john richard allwein/, "art-obit-johnr"],
    [/jacob k\. falk/, "art-obit-jacob-falk"],
    [/c\. cyril arnold/, "art-obit-cc-arnold"],
    [/guy a\. hartman/, "art-obit-guy-a-hartman"],
    [/mary allwein/, "art-obit-polly"],
    [/henry f\. falk/, "art-obit-henry-falk"],
    [/marjorie a\. falk/, "art-obit-marjorie"],
    [/goshenhoppen marriage/, "art-goshenhoppen-marriage"],
    [/goshenhoppen mission/, "art-img-goshenhoppen"],
    [/annville/, "art-img-annville"],
    [/st\. andrew passenger list, pp\. 303/, "art-standrew-p303"],
    [/st\. andrew passenger list, pp\. 303/, "art-standrew-p304"],
    [/st\. andrew passenger list, pp\. 303/, "art-standrew-p305"],
    [/artistic reconstruction of the ship st\. andrew/, "art-standrew-reconstruction"],
    [/st\. andrew|st andrew/, "art-standrew"],
    [/deed book 1o/, "art-deed-1o-325"],
    [/deed book 1o/, "art-deed-1o-326"],
    [/deed book 1o/, "art-deed-1o-327"],
    [/deed book 1o/, "art-deed-1o-328"],
    [/deed book 1o/, "art-deed-1o-329"],
    [/grantee and grantor indexes/, "art-grantee-index-allwein"],
    [/grantee and grantor indexes/, "art-grantor-index-allwein"],
    [/biographical annals of lebanon county, 1904: moses/, "art-beers-arnold"],
    [/biographical annals/, "art-beers-1904"],
    [/lebanon sanatorium hospital birth certificate/, "art-hartman-birth-hospital-1943"],
    [/lebanon sanatorium family history/, "art-hartman-birth-family-history-1943"],
    [/marriage certificate: jacob karl falk/, "art-falk-hartman-marriage-1961"],
    [/divorce order: mary carolyn falk/, "art-falk-divorce-1996"],
    [/notice of election to retake prior name/, "art-hartman-name-election-1996"],
    [/acknowledgment of retaken name/, "art-hartman-name-ack-1996"],
    [/charles c\. arnold/, "art-death-cc-arnold"],
    [/william john arnold/, "art-death-william-arnold"],
    [/william john snyder/, "art-death-wj-snyder"],
    [/anna e\. snyder/, "art-death-anna-snyder"],
    [/ambrose seyfert/, "art-death-ambrose-seyfert"],
    [/john william allwein/, "art-death-john-william-allwein"],
    [/francis aloysius allwein/, "art-death-francis-allwein"],
    [/amanda elizabeth allwein/, "art-death-amanda-allwein"],
    [/anna fisher/, "art-death-anna-fisher"],
    [/guy a\. hartman/, "art-death-guy-hartman"],
    [/samuel a\. hartman/, "art-death-samuel-hartman"],
    [/veszpr/, "art-img-veszprem"],
    [/croatia-slavonia/, "art-img-croatia"],
    [/1850 us federal census, bethel township/, "art-census-1850-philip"],
    [/philip alwine/, "art-census-1850-philip"],
  ];
  for (const [pattern, id] of rules) {
    if (pattern.test(text) && !ids.includes(id)) ids.push(id);
  }
  return ids;
}
