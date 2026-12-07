import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  ShieldCheck,
  Database,
  BarChart3,
  FileCheck2,
  FileSpreadsheet,
  Layers,
} from "lucide-react";

const PILLARS = [
  {
    icon: ShieldCheck,
    title: "Zero-Fabrication Architecture",
    desc: "Missing dates, venues, or counts become explicit placeholders rather than invented claims.",
  },
  {
    icon: BarChart3,
    title: "Python Computes, AI Writes",
    desc: "Attendance rates, department charts, and VADER feedback sentiment come from deterministic Python.",
  },
  {
    icon: Database,
    title: "FAISS RAG Traceability",
    desc: "Every paragraph links back to clickable source passages, rows, and uploaded event photos.",
  },
  {
    icon: Layers,
    title: "Smart Template Studio",
    desc: "Automatic template recommendations across workshops, seminars, internships, projects, and institutional events.",
  },
  {
    icon: FileSpreadsheet,
    title: "Multi-Format Ingestion",
    desc: "Upload PDFs, DOCX, TXT, CSV/XLSX sheets, and JPG/PNG photos with duplicate & PII detection.",
  },
  {
    icon: FileCheck2,
    title: "Consistent DOCX & PDF Exports",
    desc: "A single Report Document Model renders identically in the live editor, DOCX, PDF, and documentation ZIP.",
  },
];

export default function LandingPage({ authed = false }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 28 }}>
      <section
        className="card"
        style={{
          padding: "36px 34px",
          borderTop: "4px solid var(--brand-primary)",
          display: "flex",
          flexDirection: "column",
          gap: 16,
        }}
      >
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <span className="badge badge-info">Institutional Report Intelligence</span>
          <span className="badge badge-success">GroqCloud AI · Ollama Local · Free Mock Mode</span>
        </div>

        <h1
          style={{
            margin: 0,
            fontSize: 32,
            lineHeight: 1.2,
            fontFamily: "var(--font-serif)",
            color: "var(--text-primary)",
            maxWidth: 780,
          }}
        >
          Turn messy event files, attendance sheets, and feedback into verified institutional reports.
        </h1>

        <p style={{ margin: 0, fontSize: 15.5, color: "var(--text-secondary)", maxWidth: 740 }}>
          EventScribe AI ingests your brochures, schedules, CSV/Excel logs, and event photos into a
          FAISS-indexed evidence base, validates facts in a Human-in-the-Loop Verification Center,
          and produces publication-ready DOCX &amp; PDF reports.
        </p>

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginTop: 6 }}>
          <Link to={authed ? "/dashboard" : "/signin"} className="btn btn-primary">
            {authed ? "Open Dashboard" : "Sign in"} <ArrowRight size={16} />
          </Link>
          <Link to={authed ? "/events/new" : "/signup"} className="btn btn-secondary">
            {authed ? "Create New Event Report" : "Create an account"}
          </Link>
          <Link to={authed ? "/templates" : "/signin"} className="btn btn-secondary">
            {authed ? "Explore Template Studio" : "Sign in to continue"}
          </Link>
        </div>
      </section>

      <section>
        <h2 style={{ margin: "0 0 14px", fontSize: 18, fontWeight: 600 }}>
          Built for Academic &amp; Institutional Documentation Standards
        </h2>
        <div className="grid-3">
          {PILLARS.map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="card">
                <div
                  style={{
                    width: 36,
                    height: 36,
                    borderRadius: 8,
                    background: "var(--brand-tint)",
                    color: "var(--brand-primary)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    marginBottom: 12,
                  }}
                >
                  <Icon size={18} />
                </div>
                <h3 style={{ margin: "0 0 6px", fontSize: 15, fontWeight: 600 }}>{item.title}</h3>
                <p style={{ margin: 0, fontSize: 13.5, color: "var(--text-secondary)" }}>
                  {item.desc}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      <section className="card" style={{ background: "#f8fafc" }}>
        <h3 style={{ margin: "0 0 10px", fontSize: 15.5 }}>End-to-End 5-Step Workflow</h3>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", fontSize: 13.5, color: "var(--text-secondary)" }}>
          <span><strong>1.</strong> Structured Event Profile</span>
          <span>→</span>
          <span><strong>2.</strong> Upload Docs &amp; Photos</span>
          <span>→</span>
          <span><strong>3.</strong> Verify Facts &amp; Analytics</span>
          <span>→</span>
          <span><strong>4.</strong> Select Recommended Template</span>
          <span>→</span>
          <span><strong>5.</strong> Edit, Cite &amp; Export PDF/DOCX</span>
        </div>
      </section>
    </div>
  );
}
