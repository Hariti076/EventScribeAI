/** Shared section numbering for the report editor (mirrors backend report_numbering). */

const LEADING_NUM = /^(?:\d+(?:\.\d+)+\.?\s+|\d+[.)]\s+|[IVXLCDM]+[.)]\s+|Section\s+\d+\s*[.:)\-–—]\s*)/i;
const MD_HEADING = /^(#{1,4})\s+(.+)$/;
const TOC_TITLES = new Set(["table of contents", "contents", "toc"]);

export function stripNumberPrefix(title = "") {
  let text = String(title || "").trim();
  while (true) {
    const next = text.replace(LEADING_NUM, "").trim();
    if (next === text) return text;
    text = next;
  }
}

function isToc(title) {
  return TOC_TITLES.has(stripNumberPrefix(title).toLowerCase());
}

function renumberSubheads(content, sectionNum) {
  if (!content) return content;
  let sub = 0;
  return String(content)
    .split("\n")
    .map((line) => {
      const m = line.trim().match(MD_HEADING);
      if (!m) return line;
      const label = stripNumberPrefix(m[2]);
      if (!label) return line;
      sub += 1;
      return `${m[1]} ${sectionNum}.${sub} ${label}`;
    })
    .join("\n");
}

function buildToc(sections) {
  const lines = [];
  for (const sec of sections) {
    if (sec.hidden || isToc(sec.title)) continue;
    lines.push(sec.title);
    for (const raw of String(sec.content || "").split("\n")) {
      const m = raw.trim().match(MD_HEADING);
      if (m) lines.push(`- ${m[2].trim()}`);
    }
  }
  return lines.length ? `Table of Contents\n\n${lines.join("\n")}` : "";
}

/** Return a new document model with contiguous 1 / 1.1 numbering. */
export function applyDocumentNumbering(docModel) {
  if (!docModel?.sections) return docModel;
  const sections = docModel.sections.map((s) => ({ ...s }));
  let n = 0;
  let tocIdx = -1;
  sections.forEach((sec, idx) => {
    const bare = stripNumberPrefix(sec.title);
    if (isToc(bare)) {
      sec.title = "Table of Contents";
      tocIdx = idx;
      return;
    }
    if (sec.hidden) {
      sec.title = bare;
      return;
    }
    n += 1;
    sec.title = bare ? `${n}. ${bare}` : `${n}.`;
    sec.content = renumberSubheads(sec.content || "", n);
  });
  if (tocIdx >= 0) {
    sections[tocIdx] = { ...sections[tocIdx], content: buildToc(sections) };
  }
  return { ...docModel, sections };
}
