import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  Save,
  RefreshCw,
  Download,
  Copy,
  Eye,
  Edit3,
  History,
  FileArchive,
  ArrowLeft,
  BookOpen,
} from "lucide-react";
import { api } from "../api/client";
import ReportRenderer from "../components/ReportRenderer";
import EvidenceDrawer from "../components/EvidenceDrawer";

export default function ReportEditorPage({ notify }) {
  const { reportId } = useParams();
  const [report, setReport] = useState(null);
  const [docModel, setDocModel] = useState(null);
  const [mode, setMode] = useState("split"); // "edit" | "preview" | "split"
  const [activeRef, setActiveRef] = useState(null);
  const [saving, setSaving] = useState(false);
  const [regenId, setRegenId] = useState(null);
  const [regenNote, setRegenNote] = useState("");
  const [showVersions, setShowVersions] = useState(false);

  const loadReport = async () => {
    try {
      const res = await api.getReport(reportId);
      setReport(res.report);
      setDocModel(res.report.document_model);
      // Select first available evidence ref automatically
      const firstRef = res.report.document_model?.sections?.find((s) => s.evidence_refs?.length)?.evidence_refs?.[0];
      if (firstRef && !activeRef) setActiveRef(firstRef);
    } catch (err) {
      notify(err.message, "error");
    }
  };

  useEffect(() => {
    loadReport();
  }, [reportId]);

  const handleSectionChange = (idx, newContent) => {
    setDocModel((prev) => {
      const next = { ...prev, sections: [...prev.sections] };
      next.sections[idx] = { ...next.sections[idx], content: newContent };
      return next;
    });
  };

  const handleSave = async (statusOverride = null) => {
    if (statusOverride === "final" && report?.missing_fields?.length > 0) {
      const ok = window.confirm(
        `This event still has ${report.missing_fields.length} missing verification item(s):\n` +
          report.missing_fields.join("\n") +
          "\n\nApprove as Final Report anyway?"
      );
      if (!ok) return;
    }
    setSaving(true);
    try {
      const res = await api.saveReport(reportId, {
        status: statusOverride || report.status,
        document_model: docModel,
        change_note: statusOverride ? `Marked as ${statusOverride}` : "Edited in Report Editor",
      });
      setReport(res.report);
      setDocModel(res.report.document_model);
      notify(`Saved version v${res.report.current_version}.`);
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleRegenerateSection = async (sectionId) => {
    setRegenId(sectionId);
    try {
      const res = await api.regenerateSection(reportId, {
        section_id: sectionId,
        instruction: regenNote,
      });
      setReport(res.report);
      setDocModel(res.report.document_model);
      setRegenNote("");
      notify("Section regenerated from verified facts and RAG sources.");
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setRegenId(null);
    }
  };

  const handleCopyAll = async () => {
    if (!docModel) return;
    const text = [
      docModel.title,
      docModel.subtitle,
      "",
      ...(docModel.sections || []).map((s) => `## ${s.title}\n\n${s.content}`),
    ].join("\n\n");
    try {
      await navigator.clipboard.writeText(text);
      notify("Full report copied to clipboard.");
    } catch {
      notify("Clipboard permission blocked; please copy manually.", "error");
    }
  };

  const handleRestoreVersion = async (vNum) => {
    try {
      const res = await api.restoreVersion(reportId, vNum);
      setReport(res.report);
      setDocModel(res.report.document_model);
      notify(`Restored snapshot from v${vNum} as v${res.report.current_version}.`);
    } catch (err) {
      notify(err.message, "error");
    }
  };

  if (!report || !docModel) {
    return <div className="card">Loading report editor...</div>;
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {/* Action Toolbar */}
      <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <Link to={`/events/${report.event_id}`} className="btn btn-secondary btn-sm">
            <ArrowLeft size={14} /> Workspace
          </Link>
          <div>
            <div style={{ fontWeight: 700, fontSize: 15.5 }}>{report.title}</div>
            <div style={{ fontSize: 12, color: "var(--text-muted)", display: "flex", gap: 8, alignItems: "center" }}>
              <span>Version v{report.current_version}</span>
              <span>·</span>
              <span className={`badge ${report.is_mock ? "badge-warn" : "badge-info"}`}>
                {report.is_mock ? "MOCK OUTPUT" : report.model_used}
              </span>
              <span className="badge badge-neutral">{report.status}</span>
            </div>
          </div>
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <div style={{ display: "inline-flex", border: "1px solid var(--border-medium)", borderRadius: 6, overflow: "hidden" }}>
            <button
              type="button"
              className={`btn btn-sm ${mode === "edit" ? "btn-primary" : "btn-secondary"}`}
              style={{ border: "none", borderRadius: 0 }}
              onClick={() => setMode("edit")}
            >
              <Edit3 size={13} /> Edit
            </button>
            <button
              type="button"
              className={`btn btn-sm ${mode === "split" ? "btn-primary" : "btn-secondary"}`}
              style={{ border: "none", borderRadius: 0 }}
              onClick={() => setMode("split")}
            >
              Split
            </button>
            <button
              type="button"
              className={`btn btn-sm ${mode === "preview" ? "btn-primary" : "btn-secondary"}`}
              style={{ border: "none", borderRadius: 0 }}
              onClick={() => setMode("preview")}
            >
              <Eye size={13} /> Preview
            </button>
          </div>

          <button type="button" className="btn btn-secondary btn-sm" onClick={handleCopyAll}>
            <Copy size={14} /> Copy
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => setShowVersions((v) => !v)}>
            <History size={14} /> Versions ({report.versions?.length || 1})
          </button>
          <button type="button" className="btn btn-primary btn-sm" disabled={saving} onClick={() => handleSave()}>
            <Save size={14} /> {saving ? "Saving..." : "Save Draft"}
          </button>
          <a href={api.docxUrl(reportId)} className="btn btn-secondary btn-sm" download>
            <Download size={14} /> DOCX
          </a>
          <a href={api.pdfUrl(reportId)} className="btn btn-secondary btn-sm" download>
            <Download size={14} /> PDF
          </a>
          <a
            href={api.previewHtmlUrl(reportId)}
            target="_blank"
            rel="noreferrer"
            className="btn btn-secondary btn-sm"
            title="Open exact A4 print/PDF HTML layout in new tab"
          >
            <Eye size={14} /> A4 HTML
          </a>
          <a href={api.zipUrl(report.event_id, reportId)} className="btn btn-secondary btn-sm" download>
            <FileArchive size={14} /> ZIP
          </a>
        </div>
      </div>

      {showVersions && (
        <div className="card">
          <h4 style={{ margin: "0 0 10px", fontSize: 14 }}>Version History</h4>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Version</th>
                  <th>Note</th>
                  <th>Provider</th>
                  <th>Saved At</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {(report.versions || []).map((v) => (
                  <tr key={v.id}>
                    <td><strong>v{v.version_number}</strong></td>
                    <td>{v.change_note}</td>
                    <td>{v.provider_used}</td>
                    <td style={{ fontSize: 12, color: "var(--text-muted)" }}>{v.created_at.slice(0, 19).replace("T", " ")}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleRestoreVersion(v.version_number)}
                      >
                        Restore
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div
        style={{
          display: "grid",
          gridTemplateColumns: mode === "split" ? "minmax(0, 1fr) minmax(0, 1fr) 320px" : "minmax(0, 1fr) 320px",
          gap: 16,
          alignItems: "start",
        }}
      >
        {(mode === "edit" || mode === "split") && (
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="card">
              <div className="form-field" style={{ marginBottom: 8 }}>
                <label>Custom Regeneration Instruction (optional)</label>
                <input
                  className="input"
                  placeholder="e.g., Make tone more concise or highlight student takeaways..."
                  value={regenNote}
                  onChange={(e) => setRegenNote(e.target.value)}
                />
              </div>
              <div style={{ display: "flex", gap: 8 }}>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleSave("reviewed")}>
                  Mark Reviewed
                </button>
                <button type="button" className="btn btn-primary btn-sm" onClick={() => handleSave("final")}>
                  Approve Final Report
                </button>
              </div>
            </div>

            {(docModel.sections || []).map((sec, idx) => (
              <div key={sec.id} className="card">
                <div className="card-header">
                  <h4 style={{ margin: 0, fontSize: 14.5 }}>{sec.title}</h4>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={regenId === sec.id}
                    onClick={() => handleRegenerateSection(sec.id)}
                  >
                    <RefreshCw size={13} />
                    {regenId === sec.id ? "Regenerating..." : "Regenerate Section"}
                  </button>
                </div>

                <textarea
                  className="textarea"
                  rows={7}
                  value={sec.content}
                  onChange={(e) => handleSectionChange(idx, e.target.value)}
                  style={{ lineHeight: 1.6 }}
                />

                {sec.evidence_refs?.length > 0 && (
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
                    {sec.evidence_refs.map((ev, eIdx) => (
                      <button
                        key={`${ev.chunk_id}-${eIdx}`}
                        type="button"
                        className="btn btn-secondary btn-sm"
                        style={{ fontSize: 11.5 }}
                        onClick={() => setActiveRef(ev)}
                      >
                        <BookOpen size={12} /> {ev.filename}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {(mode === "preview" || mode === "split") && (
          <div>
            <ReportRenderer
              documentModel={docModel}
              reportStatus={report.status}
              onSelectEvidence={setActiveRef}
            />
          </div>
        )}

        <div style={{ display: "flex", flexDirection: "column", gap: 14, position: "sticky", top: 74 }}>
          <EvidenceDrawer activeRef={activeRef} onClose={() => setActiveRef(null)} />
          {docModel.missing_fields?.length > 0 && (
            <div className="card" style={{ background: "var(--status-warn-bg)", borderColor: "#fcd34d" }}>
              <div style={{ fontWeight: 700, fontSize: 13, color: "var(--status-warn-text)", marginBottom: 6 }}>
                Unverified / Missing Indicators
              </div>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "var(--status-warn-text)" }}>
                {docModel.missing_fields.map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
