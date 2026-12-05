import React, { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes, useLocation } from "react-router-dom";
import Sidebar from "./components/Sidebar";
import TopBar from "./components/TopBar";
import Toast from "./components/Toast";
import LandingPage from "./pages/LandingPage";
import DashboardPage from "./pages/DashboardPage";
import NewEventPage from "./pages/NewEventPage";
import WorkspacePage from "./pages/WorkspacePage";
import TemplateStudioPage from "./pages/TemplateStudioPage";
import ReportEditorPage from "./pages/ReportEditorPage";
import ArchivePage from "./pages/ArchivePage";
import SettingsPage from "./pages/SettingsPage";
import { api } from "./api/client";

const TITLE_MAP = {
  "/": "Overview",
  "/dashboard": "Dashboard",
  "/events/new": "New Event Report",
  "/templates": "Smart Template Studio",
  "/archive": "Report Archive",
  "/settings": "Settings & Usage",
};

function AppShell() {
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [providerMode, setProviderMode] = useState("mock");
  const [toast, setToast] = useState(null);

  const notify = (message, type = "success") => {
    setToast({ message, type });
    window.clearTimeout(window.__esToastTimer);
    window.__esToastTimer = window.setTimeout(() => setToast(null), 4200);
  };

  useEffect(() => {
    api
      .getSettings()
      .then((res) => setProviderMode(res.llm_provider || "mock"))
      .catch(() => {});
  }, []);

  const title =
    TITLE_MAP[location.pathname] ||
    (location.pathname.startsWith("/reports/") ? "Report Editor & Evidence" : "Event Workspace");

  return (
    <div className="app-shell">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main-area">
        <TopBar
          title={title}
          providerMode={providerMode}
          onToggleSidebar={() => setSidebarOpen((o) => !o)}
        />
        <main className="page-content">
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/dashboard" element={<DashboardPage notify={notify} />} />
            <Route path="/events/new" element={<NewEventPage notify={notify} />} />
            <Route path="/events/:eventId" element={<WorkspacePage notify={notify} />} />
            <Route path="/templates" element={<TemplateStudioPage notify={notify} />} />
            <Route path="/reports/:reportId" element={<ReportEditorPage notify={notify} />} />
            <Route path="/archive" element={<ArchivePage notify={notify} />} />
            <Route
              path="/settings"
              element={<SettingsPage notify={notify} onSettingsChanged={setProviderMode} />}
            />
          </Routes>
        </main>
      </div>
      <Toast toast={toast} onDismiss={() => setToast(null)} />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  );
}
