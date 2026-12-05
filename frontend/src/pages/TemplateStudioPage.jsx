import React, { useEffect, useState } from "react";
import { Layers, Check, Sparkles } from "lucide-react";
import { api } from "../api/client";

export default function TemplateStudioPage({ notify }) {
  const [templates, setTemplates] = useState([]);
  const [events, setEvents] = useState([]);
  const [selectedEventId, setSelectedEventId] = useState("");
  const [active, setActive] = useState(null);
  const [branding, setBranding] = useState({
    institution_name: "Department of Computer Science & Engineering",
    primary_color: "#1E3A5F",
    header_text: "Official Institutional Event Report",
    footer_text: "Verified Event Documentation · EventScribe AI",
    font_family: "Georgia",
  });

  useEffect(() => {
    Promise.all([api.listTemplates(), api.listEvents()])
      .then(([tplRes, evRes]) => {
        const list = tplRes.templates || [];
        const evs = evRes.events || [];
        setTemplates(list);
        setEvents(evs);
        if (list.length) setActive(list[0]);
        if (evs.length) setSelectedEventId(evs[0].id);
      })
      .catch((err) => notify(err.message, "error"));
  }, []);

  useEffect(() => {
    if (!selectedEventId) return;
    api
      .recommendTemplates(selectedEventId)
      .then((res) => {
        const rec = res.templates || [];
        setTemplates(rec);
        if (rec.length) setActive(rec[0]);
      })
      .catch(() => {});
  }, [selectedEventId]);

  const saveBrandingDefaults = async () => {
    try {
      await api.updateSettings({
        institution_name: branding.institution_name,
        primary_color: branding.primary_color,
        header_text: branding.header_text,
        footer_text: branding.footer_text,
      });
      notify("Global branding defaults saved for future reports.");
    } catch (err) {
      notify(err.message, "error");
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 22, fontWeight: 700 }}>Smart Template Studio</h1>
          <p style={{ margin: "4px 0 0", fontSize: 13.5, color: "var(--text-secondary)" }}>
            Inspect template recommendations scored against your event category and verified evidence, and customize live branding.
          </p>
        </div>

        {events.length > 0 && (
          <div style={{ minWidth: 280 }}>
            <label style={{ fontSize: 12, fontWeight: 600, color: "var(--text-secondary)", display: "block", marginBottom: 4 }}>
              Evaluate Recommendations For Event
            </label>
            <select
              className="select"
              value={selectedEventId}
              onChange={(e) => setSelectedEventId(e.target.value)}
            >
              {events.map((ev) => (
                <option key={ev.id} value={ev.id}>
                  {ev.title} ({ev.readiness_score}% ready)
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      <div className="grid-2">
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {templates.map((tpl) => {
            const isSel = active?.id === tpl.id;
            return (
              <div
                key={tpl.id}
                className="card"
                onClick={() => setActive(tpl)}
                style={{
                  cursor: "pointer",
                  border: isSel ? "2px solid var(--brand-primary)" : "1px solid var(--border-light)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, fontWeight: 600, fontSize: 15 }}>
                    <Layers size={16} color="var(--brand-primary)" />
                    {tpl.name}
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    {tpl.recommendation_score != null && (
                      <span className="badge badge-success">
                        <Sparkles size={11} /> {tpl.recommendation_score}% Match
                      </span>
                    )}
                    <span className="badge badge-info">{tpl.writing_style} · {tpl.default_length}</span>
                  </div>
                </div>
                <p style={{ margin: "0 0 8px", fontSize: 13, color: "var(--text-secondary)" }}>{tpl.description}</p>
                {tpl.recommendation_reasons?.length > 0 && (
                  <div style={{ fontSize: 12, color: "var(--brand-primary)", marginBottom: 8 }}>
                    {tpl.recommendation_reasons.join(" · ")}
                  </div>
                )}
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  {(tpl.categories || []).map((c) => (
                    <span key={c} className="badge badge-neutral">
                      {c.replace("_", " ")}
                    </span>
                  ))}
                  {(tpl.matched_evidence || []).map((ev) => (
                    <span key={ev} className="badge badge-success">
                      Evidence: {ev}
                    </span>
                  ))}
                </div>
              </div>
            );
          })}

          <div className="card">
            <h3 className="card-title" style={{ marginBottom: 12 }}>Institutional Branding Controls</h3>
            <div className="form-field">
              <label>Institution / Department Header</label>
              <input
                className="input"
                value={branding.institution_name}
                onChange={(e) => setBranding({ ...branding, institution_name: e.target.value })}
              />
            </div>
            <div className="grid-2">
              <div className="form-field">
                <label>Primary Accent Color</label>
                <input
                  className="input"
                  type="color"
                  style={{ height: 40, padding: 4 }}
                  value={branding.primary_color}
                  onChange={(e) => setBranding({ ...branding, primary_color: e.target.value })}
                />
              </div>
              <div className="form-field">
                <label>Preview Font</label>
                <select
                  className="select"
                  value={branding.font_family}
                  onChange={(e) => setBranding({ ...branding, font_family: e.target.value })}
                >
                  <option value="Georgia">Georgia (Editorial Serif)</option>
                  <option value="Inter">Inter (Modern Sans)</option>
                  <option value="Times New Roman">Times New Roman (Academic)</option>
                </select>
              </div>
            </div>
            <div className="form-field">
              <label>Footer Notice</label>
              <input
                className="input"
                value={branding.footer_text}
                onChange={(e) => setBranding({ ...branding, footer_text: e.target.value })}
              />
            </div>
            <button type="button" className="btn btn-primary" onClick={saveBrandingDefaults}>
              <Check size={15} /> Save Branding Defaults
            </button>
          </div>
        </div>

        <div className="card" style={{ fontFamily: branding.font_family, background: "#ffffff" }}>
          <div style={{ height: 5, background: branding.primary_color, marginBottom: 12 }} />
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", borderBottom: `1.5px solid ${branding.primary_color}`, paddingBottom: 8, marginBottom: 14, display: "flex", justifyContent: "space-between", fontFamily: "var(--font-sans)" }}>
            <strong>{branding.institution_name}</strong>
            <span>{branding.header_text}</span>
          </div>
          {active ? (
            <>
              <span className="badge badge-info" style={{ fontFamily: "var(--font-sans)", marginBottom: 8 }}>A4 Template Blueprint Preview</span>
              <h2 style={{ margin: "6px 0", color: branding.primary_color }}>{active.name}</h2>
              <p style={{ fontSize: 13.5, color: "var(--text-secondary)", marginBottom: 16 }}>{active.description}</p>

              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {(active.sections || []).map((s) => (
                  <div key={s.id} style={{ padding: 12, background: "#f8fafc", borderLeft: `3px solid ${branding.primary_color}`, borderRadius: 6 }}>
                    <div style={{ fontWeight: 600, fontSize: 14, color: branding.primary_color }}>{s.title}</div>
                    <div style={{ fontSize: 12, color: "var(--text-muted)", fontFamily: "var(--font-sans)", marginTop: 3 }}>
                      RAG Evidence Focus: {s.query}
                    </div>
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 22, paddingTop: 10, borderTop: "1px solid var(--border-light)", textAlign: "center", fontSize: 11.5, color: "var(--text-muted)", fontFamily: "var(--font-sans)" }}>
                {branding.footer_text}
              </div>
            </>
          ) : (
            <p>Select a template to preview its structure.</p>
          )}
        </div>
      </div>
    </div>
  );
}
