// import { useState, useEffect, useRef } from "react";

// // ─── Design Tokens ────────────────────────────────────────────────────────────
// const THEME = {
//   bg: "#080C14",
//   surface: "#0D1525",
//   surfaceAlt: "#111C30",
//   border: "#1A2845",
//   borderBright: "#1E3460",
//   accent: "#0066FF",
//   accentDim: "#0044BB",
//   accentGlow: "rgba(0,102,255,0.15)",
//   teal: "#00C4A0",
//   tealDim: "rgba(0,196,160,0.12)",
//   amber: "#F59E0B",
//   red: "#EF4444",
//   redDim: "rgba(239,68,68,0.12)",
//   green: "#10B981",
//   greenDim: "rgba(16,185,129,0.12)",
//   purple: "#8B5CF6",
//   purpleDim: "rgba(139,92,246,0.12)",
//   textPrimary: "#E8F0FE",
//   textSecondary: "#7B9CC4",
//   textMuted: "#3D5A80",
//   fontDisplay: "'Chakra Petch', monospace",
//   fontBody: "'IBM Plex Sans', sans-serif",
//   fontMono: "'IBM Plex Mono', monospace",
// };

// const css = `
//   @import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@400;500;600;700&family=IBM+Plex+Sans:wght@300;400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap');

//   *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

//   body {
//     background: ${THEME.bg};
//     color: ${THEME.textPrimary};
//     font-family: ${THEME.fontBody};
//     font-size: 13px;
//     line-height: 1.5;
//     overflow: hidden;
//   }

//   ::-webkit-scrollbar { width: 4px; height: 4px; }
//   ::-webkit-scrollbar-track { background: ${THEME.bg}; }
//   ::-webkit-scrollbar-thumb { background: ${THEME.borderBright}; border-radius: 2px; }

//   .platform-root {
//     display: flex;
//     height: 100vh;
//     width: 100vw;
//     overflow: hidden;
//     position: relative;
//   }

//   /* Grid background */
//   .platform-root::before {
//     content: '';
//     position: fixed;
//     inset: 0;
//     background-image:
//       linear-gradient(rgba(0,102,255,0.03) 1px, transparent 1px),
//       linear-gradient(90deg, rgba(0,102,255,0.03) 1px, transparent 1px);
//     background-size: 40px 40px;
//     pointer-events: none;
//     z-index: 0;
//   }

//   /* ── Sidebar ── */
//   .sidebar {
//     width: 220px;
//     min-width: 220px;
//     background: ${THEME.surface};
//     border-right: 1px solid ${THEME.border};
//     display: flex;
//     flex-direction: column;
//     z-index: 10;
//     position: relative;
//   }

//   .sidebar-logo {
//     padding: 18px 16px 14px;
//     border-bottom: 1px solid ${THEME.border};
//   }

//   .logo-mark {
//     display: flex;
//     align-items: center;
//     gap: 10px;
//   }

//   .logo-icon {
//     width: 30px;
//     height: 30px;
//     background: linear-gradient(135deg, ${THEME.accent}, ${THEME.teal});
//     border-radius: 6px;
//     display: flex;
//     align-items: center;
//     justify-content: center;
//     font-family: ${THEME.fontDisplay};
//     font-weight: 700;
//     font-size: 14px;
//     color: #fff;
//     letter-spacing: -0.5px;
//   }

//   .logo-text {
//     font-family: ${THEME.fontDisplay};
//     font-size: 13px;
//     font-weight: 600;
//     color: ${THEME.textPrimary};
//     letter-spacing: 0.05em;
//     line-height: 1.1;
//   }

//   .logo-sub {
//     font-size: 9px;
//     color: ${THEME.textMuted};
//     letter-spacing: 0.15em;
//     text-transform: uppercase;
//     font-family: ${THEME.fontMono};
//   }

//   .sidebar-section {
//     padding: 6px 0;
//     border-bottom: 1px solid ${THEME.border};
//   }

//   .sidebar-section-label {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     letter-spacing: 0.2em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//     padding: 8px 16px 4px;
//   }

//   .nav-item {
//     display: flex;
//     align-items: center;
//     gap: 10px;
//     padding: 7px 16px;
//     cursor: pointer;
//     transition: all 0.15s;
//     border-left: 2px solid transparent;
//     color: ${THEME.textSecondary};
//     font-size: 12.5px;
//   }

//   .nav-item:hover {
//     background: ${THEME.surfaceAlt};
//     color: ${THEME.textPrimary};
//   }

//   .nav-item.active {
//     background: ${THEME.accentGlow};
//     border-left-color: ${THEME.accent};
//     color: ${THEME.textPrimary};
//   }

//   .nav-item .nav-icon {
//     width: 15px;
//     height: 15px;
//     opacity: 0.7;
//     flex-shrink: 0;
//   }

//   .nav-item.active .nav-icon { opacity: 1; }

//   .nav-badge {
//     margin-left: auto;
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     padding: 1px 5px;
//     border-radius: 3px;
//     background: ${THEME.redDim};
//     color: ${THEME.red};
//     border: 1px solid rgba(239,68,68,0.2);
//   }

//   .nav-badge.ok {
//     background: ${THEME.greenDim};
//     color: ${THEME.green};
//     border-color: rgba(16,185,129,0.2);
//   }

//   .nav-badge.warn {
//     background: rgba(245,158,11,0.12);
//     color: ${THEME.amber};
//     border-color: rgba(245,158,11,0.2);
//   }

//   .sidebar-footer {
//     margin-top: auto;
//     padding: 12px 16px;
//     border-top: 1px solid ${THEME.border};
//   }

//   .user-card {
//     display: flex;
//     align-items: center;
//     gap: 8px;
//   }

//   .user-avatar {
//     width: 28px;
//     height: 28px;
//     border-radius: 50%;
//     background: linear-gradient(135deg, #1E40AF, #0066FF);
//     display: flex;
//     align-items: center;
//     justify-content: center;
//     font-family: ${THEME.fontDisplay};
//     font-size: 11px;
//     font-weight: 600;
//     color: #fff;
//     flex-shrink: 0;
//   }

//   .user-info { flex: 1; min-width: 0; }
//   .user-name { font-size: 12px; font-weight: 500; color: ${THEME.textPrimary}; }
//   .user-role { font-size: 10px; color: ${THEME.textMuted}; font-family: ${THEME.fontMono}; }

//   .security-chip {
//     margin-top: 8px;
//     display: flex;
//     align-items: center;
//     gap: 5px;
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     color: ${THEME.green};
//     letter-spacing: 0.1em;
//   }

//   .pulse-dot {
//     width: 5px;
//     height: 5px;
//     border-radius: 50%;
//     background: ${THEME.green};
//     animation: pulse 2s infinite;
//   }

//   @keyframes pulse {
//     0%, 100% { opacity: 1; }
//     50% { opacity: 0.3; }
//   }

//   /* ── Main ── */
//   .main-area {
//     flex: 1;
//     display: flex;
//     flex-direction: column;
//     overflow: hidden;
//     position: relative;
//     z-index: 1;
//   }

//   /* ── Topbar ── */
//   .topbar {
//     height: 48px;
//     background: ${THEME.surface};
//     border-bottom: 1px solid ${THEME.border};
//     display: flex;
//     align-items: center;
//     padding: 0 20px;
//     gap: 16px;
//     flex-shrink: 0;
//     z-index: 5;
//   }

//   .topbar-breadcrumb {
//     display: flex;
//     align-items: center;
//     gap: 6px;
//     font-family: ${THEME.fontMono};
//     font-size: 11px;
//   }

//   .bc-segment { color: ${THEME.textMuted}; }
//   .bc-sep { color: ${THEME.border}; }
//   .bc-current { color: ${THEME.textPrimary}; }

//   .topbar-actions {
//     margin-left: auto;
//     display: flex;
//     align-items: center;
//     gap: 10px;
//   }

//   .alert-bell {
//     position: relative;
//     cursor: pointer;
//     padding: 4px;
//     border-radius: 4px;
//     color: ${THEME.textSecondary};
//     transition: color 0.15s;
//   }

//   .alert-bell:hover { color: ${THEME.textPrimary}; }

//   .bell-badge {
//     position: absolute;
//     top: 2px;
//     right: 2px;
//     width: 7px;
//     height: 7px;
//     background: ${THEME.red};
//     border-radius: 50%;
//     border: 1px solid ${THEME.surface};
//   }

//   .env-selector {
//     display: flex;
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 4px;
//     overflow: hidden;
//   }

//   .env-btn {
//     padding: 4px 10px;
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     letter-spacing: 0.08em;
//     cursor: pointer;
//     color: ${THEME.textMuted};
//     transition: all 0.15s;
//     border: none;
//     background: none;
//   }

//   .env-btn.active {
//     background: ${THEME.accent};
//     color: #fff;
//   }

//   .compliance-badge {
//     display: flex;
//     align-items: center;
//     gap: 5px;
//     padding: 3px 10px;
//     border-radius: 4px;
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     letter-spacing: 0.05em;
//     background: ${THEME.greenDim};
//     border: 1px solid rgba(16,185,129,0.25);
//     color: ${THEME.green};
//   }

//   /* ── Content ── */
//   .content-area {
//     flex: 1;
//     overflow-y: auto;
//     overflow-x: hidden;
//     padding: 20px;
//     display: flex;
//     flex-direction: column;
//     gap: 16px;
//   }

//   /* ── Cards ── */
//   .card {
//     background: ${THEME.surface};
//     border: 1px solid ${THEME.border};
//     border-radius: 8px;
//     overflow: hidden;
//   }

//   .card-header {
//     padding: 12px 16px;
//     border-bottom: 1px solid ${THEME.border};
//     display: flex;
//     align-items: center;
//     justify-content: space-between;
//     gap: 10px;
//   }

//   .card-title {
//     font-family: ${THEME.fontDisplay};
//     font-size: 12px;
//     font-weight: 600;
//     letter-spacing: 0.08em;
//     text-transform: uppercase;
//     color: ${THEME.textPrimary};
//     display: flex;
//     align-items: center;
//     gap: 8px;
//   }

//   .card-title-dot {
//     width: 6px;
//     height: 6px;
//     border-radius: 50%;
//     background: ${THEME.accent};
//     flex-shrink: 0;
//   }

//   .card-actions { display: flex; gap: 8px; align-items: center; }

//   .card-body { padding: 16px; }

//   /* ── KPI Row ── */
//   .kpi-grid {
//     display: grid;
//     grid-template-columns: repeat(6, 1fr);
//     gap: 12px;
//   }

//   .kpi-tile {
//     background: ${THEME.surface};
//     border: 1px solid ${THEME.border};
//     border-radius: 8px;
//     padding: 14px 16px;
//     display: flex;
//     flex-direction: column;
//     gap: 4px;
//     transition: border-color 0.2s;
//     cursor: default;
//   }

//   .kpi-tile:hover { border-color: ${THEME.borderBright}; }

//   .kpi-label {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     letter-spacing: 0.15em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//   }

//   .kpi-value {
//     font-family: ${THEME.fontDisplay};
//     font-size: 26px;
//     font-weight: 700;
//     line-height: 1;
//     margin: 2px 0;
//   }

//   .kpi-delta {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     display: flex;
//     align-items: center;
//     gap: 3px;
//   }

//   .kpi-delta.up { color: ${THEME.green}; }
//   .kpi-delta.down { color: ${THEME.red}; }
//   .kpi-delta.neutral { color: ${THEME.textMuted}; }

//   /* ── Layout helpers ── */
//   .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
//   .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; }
//   .grid-2-1 { display: grid; grid-template-columns: 2fr 1fr; gap: 16px; }
//   .grid-1-2 { display: grid; grid-template-columns: 1fr 2fr; gap: 16px; }

//   /* ── Compliance Score Ring ── */
//   .compliance-ring-wrap {
//     display: flex;
//     flex-direction: column;
//     align-items: center;
//     justify-content: center;
//     gap: 8px;
//     padding: 20px;
//   }

//   .ring-label {
//     font-family: ${THEME.fontDisplay};
//     font-size: 11px;
//     letter-spacing: 0.1em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//     text-align: center;
//   }

//   .ring-value {
//     font-family: ${THEME.fontDisplay};
//     font-size: 36px;
//     font-weight: 700;
//     color: ${THEME.green};
//     text-align: center;
//   }

//   /* ── Framework bars ── */
//   .framework-bar-wrap {
//     display: flex;
//     flex-direction: column;
//     gap: 10px;
//   }

//   .framework-row {
//     display: flex;
//     align-items: center;
//     gap: 10px;
//   }

//   .framework-name {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     color: ${THEME.textSecondary};
//     width: 80px;
//     flex-shrink: 0;
//   }

//   .bar-track {
//     flex: 1;
//     height: 4px;
//     background: ${THEME.surfaceAlt};
//     border-radius: 2px;
//     overflow: hidden;
//   }

//   .bar-fill {
//     height: 100%;
//     border-radius: 2px;
//     transition: width 0.8s cubic-bezier(0.4,0,0.2,1);
//   }

//   .bar-pct {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     width: 32px;
//     text-align: right;
//     color: ${THEME.textSecondary};
//     flex-shrink: 0;
//   }

//   /* ── Finding rows ── */
//   .finding-list { display: flex; flex-direction: column; }

//   .finding-row {
//     display: flex;
//     align-items: flex-start;
//     gap: 10px;
//     padding: 10px 16px;
//     border-bottom: 1px solid ${THEME.border};
//     transition: background 0.15s;
//     cursor: pointer;
//   }

//   .finding-row:last-child { border-bottom: none; }
//   .finding-row:hover { background: ${THEME.surfaceAlt}; }

//   .severity-chip {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     padding: 2px 6px;
//     border-radius: 3px;
//     letter-spacing: 0.05em;
//     text-transform: uppercase;
//     flex-shrink: 0;
//     margin-top: 1px;
//   }

//   .sev-critical {
//     background: rgba(239,68,68,0.15);
//     color: ${THEME.red};
//     border: 1px solid rgba(239,68,68,0.3);
//   }

//   .sev-high {
//     background: rgba(245,158,11,0.12);
//     color: ${THEME.amber};
//     border: 1px solid rgba(245,158,11,0.25);
//   }

//   .sev-medium {
//     background: rgba(139,92,246,0.12);
//     color: ${THEME.purple};
//     border: 1px solid rgba(139,92,246,0.2);
//   }

//   .sev-low {
//     background: ${THEME.tealDim};
//     color: ${THEME.teal};
//     border: 1px solid rgba(0,196,160,0.2);
//   }

//   .finding-content { flex: 1; min-width: 0; }
//   .finding-title { font-size: 12px; color: ${THEME.textPrimary}; margin-bottom: 2px; }
//   .finding-meta {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     color: ${THEME.textMuted};
//     display: flex;
//     gap: 10px;
//     flex-wrap: wrap;
//   }

//   .finding-meta span { display: flex; align-items: center; gap: 3px; }

//   .finding-actions {
//     display: flex;
//     gap: 5px;
//     flex-shrink: 0;
//   }

//   /* ── Buttons ── */
//   .btn {
//     display: inline-flex;
//     align-items: center;
//     gap: 5px;
//     padding: 5px 12px;
//     border-radius: 4px;
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     letter-spacing: 0.06em;
//     cursor: pointer;
//     transition: all 0.15s;
//     border: 1px solid transparent;
//     text-transform: uppercase;
//   }

//   .btn-primary {
//     background: ${THEME.accent};
//     color: #fff;
//     border-color: ${THEME.accentDim};
//   }

//   .btn-primary:hover { background: #0052CC; }

//   .btn-ghost {
//     background: transparent;
//     color: ${THEME.textSecondary};
//     border-color: ${THEME.border};
//   }

//   .btn-ghost:hover {
//     color: ${THEME.textPrimary};
//     border-color: ${THEME.borderBright};
//   }

//   .btn-danger {
//     background: ${THEME.redDim};
//     color: ${THEME.red};
//     border-color: rgba(239,68,68,0.3);
//   }

//   .btn-success {
//     background: ${THEME.greenDim};
//     color: ${THEME.green};
//     border-color: rgba(16,185,129,0.3);
//   }

//   /* ── Pipeline ── */
//   .pipeline-stages {
//     display: flex;
//     align-items: stretch;
//     gap: 0;
//     overflow-x: auto;
//     padding: 16px;
//   }

//   .pipeline-stage {
//     display: flex;
//     flex-direction: column;
//     align-items: center;
//     gap: 8px;
//     min-width: 100px;
//     padding: 0 8px;
//     position: relative;
//   }

//   .pipeline-stage:not(:last-child)::after {
//     content: '';
//     position: absolute;
//     top: 18px;
//     right: -8px;
//     width: 16px;
//     height: 2px;
//     background: ${THEME.border};
//     z-index: 1;
//   }

//   .pipeline-stage.done::after { background: ${THEME.green}; }
//   .pipeline-stage.running::after { background: ${THEME.accent}; }

//   .stage-circle {
//     width: 36px;
//     height: 36px;
//     border-radius: 50%;
//     border: 2px solid ${THEME.border};
//     display: flex;
//     align-items: center;
//     justify-content: center;
//     font-size: 14px;
//     background: ${THEME.surfaceAlt};
//     flex-shrink: 0;
//     position: relative;
//     z-index: 2;
//   }

//   .pipeline-stage.done .stage-circle {
//     border-color: ${THEME.green};
//     background: ${THEME.greenDim};
//   }

//   .pipeline-stage.running .stage-circle {
//     border-color: ${THEME.accent};
//     background: ${THEME.accentGlow};
//     animation: stagePulse 1.5s infinite;
//   }

//   .pipeline-stage.failed .stage-circle {
//     border-color: ${THEME.red};
//     background: ${THEME.redDim};
//   }

//   .pipeline-stage.blocked .stage-circle {
//     border-color: ${THEME.amber};
//     background: rgba(245,158,11,0.1);
//   }

//   @keyframes stagePulse {
//     0%, 100% { box-shadow: 0 0 0 0 rgba(0,102,255,0.3); }
//     50% { box-shadow: 0 0 0 6px rgba(0,102,255,0); }
//   }

//   .stage-name {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     letter-spacing: 0.08em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//     text-align: center;
//     line-height: 1.3;
//   }

//   .stage-status {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     text-align: center;
//   }

//   .pipeline-stage.done .stage-status { color: ${THEME.green}; }
//   .pipeline-stage.running .stage-status { color: ${THEME.accent}; }
//   .pipeline-stage.failed .stage-status { color: ${THEME.red}; }
//   .pipeline-stage.blocked .stage-status { color: ${THEME.amber}; }

//   /* ── Resource table ── */
//   .resource-table {
//     width: 100%;
//     border-collapse: collapse;
//   }

//   .resource-table th {
//     text-align: left;
//     padding: 8px 16px;
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     letter-spacing: 0.15em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//     border-bottom: 1px solid ${THEME.border};
//     background: ${THEME.surfaceAlt};
//   }

//   .resource-table td {
//     padding: 9px 16px;
//     font-size: 12px;
//     border-bottom: 1px solid ${THEME.border};
//     vertical-align: middle;
//   }

//   .resource-table tr:last-child td { border-bottom: none; }
//   .resource-table tr:hover td { background: ${THEME.surfaceAlt}; }

//   .resource-name {
//     font-family: ${THEME.fontMono};
//     font-size: 11px;
//     color: ${THEME.textPrimary};
//   }

//   .resource-type {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     color: ${THEME.textSecondary};
//     padding: 1px 6px;
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 3px;
//     display: inline-block;
//   }

//   .drift-badge {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     padding: 2px 6px;
//     border-radius: 3px;
//     letter-spacing: 0.05em;
//   }

//   .drift-none { background: ${THEME.greenDim}; color: ${THEME.green}; border: 1px solid rgba(16,185,129,0.2); }
//   .drift-detected { background: ${THEME.redDim}; color: ${THEME.red}; border: 1px solid rgba(239,68,68,0.2); }

//   /* ── Event feed ── */
//   .event-feed { display: flex; flex-direction: column; max-height: 280px; overflow-y: auto; }

//   .event-item {
//     display: flex;
//     align-items: flex-start;
//     gap: 10px;
//     padding: 8px 16px;
//     border-bottom: 1px solid ${THEME.border};
//     font-size: 11.5px;
//   }

//   .event-item:last-child { border-bottom: none; }

//   .event-time {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     color: ${THEME.textMuted};
//     white-space: nowrap;
//     padding-top: 1px;
//     min-width: 46px;
//   }

//   .event-icon {
//     width: 16px;
//     height: 16px;
//     border-radius: 50%;
//     display: flex;
//     align-items: center;
//     justify-content: center;
//     font-size: 8px;
//     flex-shrink: 0;
//     margin-top: 1px;
//   }

//   .event-icon.ok { background: ${THEME.greenDim}; }
//   .event-icon.warn { background: rgba(245,158,11,0.12); }
//   .event-icon.err { background: ${THEME.redDim}; }
//   .event-icon.info { background: ${THEME.accentGlow}; }

//   .event-text { color: ${THEME.textSecondary}; flex: 1; }
//   .event-text strong { color: ${THEME.textPrimary}; font-weight: 500; }

//   /* ── Cloud tags ── */
//   .cloud-tag {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     padding: 1px 6px;
//     border-radius: 3px;
//     letter-spacing: 0.05em;
//     text-transform: uppercase;
//   }

//   .cloud-aws { background: rgba(255,153,0,0.1); color: #FF9900; border: 1px solid rgba(255,153,0,0.2); }
//   .cloud-azure { background: rgba(0,120,212,0.1); color: #0078D4; border: 1px solid rgba(0,120,212,0.2); }
//   .cloud-gcp { background: rgba(52,168,83,0.1); color: #34A853; border: 1px solid rgba(52,168,83,0.2); }

//   /* ── Terraform preview ── */
//   .code-block {
//     background: #050810;
//     border: 1px solid ${THEME.border};
//     border-radius: 6px;
//     padding: 14px 16px;
//     font-family: ${THEME.fontMono};
//     font-size: 11px;
//     line-height: 1.7;
//     overflow-x: auto;
//     position: relative;
//   }

//   .code-block pre { margin: 0; }

//   .tf-keyword { color: #60A5FA; }
//   .tf-resource { color: #34D399; }
//   .tf-string { color: #FCA5A5; }
//   .tf-var { color: #C084FC; }
//   .tf-comment { color: #4B5563; font-style: italic; }
//   .tf-number { color: ${THEME.amber}; }

//   .code-copy-btn {
//     position: absolute;
//     top: 8px;
//     right: 8px;
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     padding: 3px 8px;
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 3px;
//     color: ${THEME.textMuted};
//     cursor: pointer;
//     letter-spacing: 0.1em;
//   }

//   /* ── FinOps ── */
//   .cost-summary-grid {
//     display: grid;
//     grid-template-columns: repeat(3, 1fr);
//     gap: 10px;
//     padding: 16px;
//   }

//   .cost-tile {
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 6px;
//     padding: 12px;
//   }

//   .cost-tile-label {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     letter-spacing: 0.15em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//     margin-bottom: 4px;
//   }

//   .cost-tile-value {
//     font-family: ${THEME.fontDisplay};
//     font-size: 20px;
//     font-weight: 700;
//     color: ${THEME.textPrimary};
//   }

//   .cost-tile-sub {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     color: ${THEME.textMuted};
//     margin-top: 2px;
//   }

//   /* ── Spend bar chart ── */
//   .spend-chart {
//     padding: 16px;
//     display: flex;
//     flex-direction: column;
//     gap: 12px;
//   }

//   .spend-row {
//     display: flex;
//     align-items: center;
//     gap: 10px;
//   }

//   .spend-service {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     color: ${THEME.textSecondary};
//     width: 90px;
//     flex-shrink: 0;
//   }

//   .spend-bar-outer {
//     flex: 1;
//     height: 6px;
//     background: ${THEME.surfaceAlt};
//     border-radius: 3px;
//     overflow: hidden;
//   }

//   .spend-bar-inner {
//     height: 100%;
//     border-radius: 3px;
//   }

//   .spend-amt {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     color: ${THEME.textSecondary};
//     width: 55px;
//     text-align: right;
//     flex-shrink: 0;
//   }

//   /* ── ITSM / Change table ── */
//   .status-pill {
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     padding: 2px 7px;
//     border-radius: 10px;
//     letter-spacing: 0.05em;
//   }

//   .status-approved { background: ${THEME.greenDim}; color: ${THEME.green}; border: 1px solid rgba(16,185,129,0.25); }
//   .status-pending { background: rgba(245,158,11,0.1); color: ${THEME.amber}; border: 1px solid rgba(245,158,11,0.25); }
//   .status-rejected { background: ${THEME.redDim}; color: ${THEME.red}; border: 1px solid rgba(239,68,68,0.25); }
//   .status-inprogress { background: ${THEME.accentGlow}; color: ${THEME.accent}; border: 1px solid rgba(0,102,255,0.25); }

//   /* ── Tabs ── */
//   .tab-bar {
//     display: flex;
//     border-bottom: 1px solid ${THEME.border};
//     padding: 0 16px;
//   }

//   .tab-btn {
//     padding: 10px 14px;
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     letter-spacing: 0.1em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//     cursor: pointer;
//     border-bottom: 2px solid transparent;
//     margin-bottom: -1px;
//     transition: all 0.15s;
//     background: none;
//     border-top: none;
//     border-left: none;
//     border-right: none;
//   }

//   .tab-btn:hover { color: ${THEME.textSecondary}; }

//   .tab-btn.active {
//     color: ${THEME.accent};
//     border-bottom-color: ${THEME.accent};
//   }

//   /* ── Golden Image workflow ── */
//   .image-build-steps {
//     display: flex;
//     flex-direction: column;
//     gap: 0;
//   }

//   .build-step {
//     display: flex;
//     gap: 12px;
//     padding: 12px 16px;
//     border-bottom: 1px solid ${THEME.border};
//     align-items: center;
//     transition: background 0.15s;
//     cursor: pointer;
//   }

//   .build-step:hover { background: ${THEME.surfaceAlt}; }
//   .build-step:last-child { border-bottom: none; }

//   .step-number {
//     width: 22px;
//     height: 22px;
//     border-radius: 50%;
//     display: flex;
//     align-items: center;
//     justify-content: center;
//     font-family: ${THEME.fontDisplay};
//     font-size: 11px;
//     font-weight: 700;
//     flex-shrink: 0;
//   }

//   .step-done { background: ${THEME.greenDim}; color: ${THEME.green}; border: 1px solid rgba(16,185,129,0.3); }
//   .step-active { background: ${THEME.accentGlow}; color: ${THEME.accent}; border: 1px solid rgba(0,102,255,0.3); animation: stagePulse 1.5s infinite; }
//   .step-pending { background: ${THEME.surfaceAlt}; color: ${THEME.textMuted}; border: 1px solid ${THEME.border}; }

//   .build-step-info { flex: 1; }
//   .build-step-name { font-size: 12.5px; color: ${THEME.textPrimary}; margin-bottom: 2px; }
//   .build-step-detail { font-family: ${THEME.fontMono}; font-size: 10px; color: ${THEME.textMuted}; }

//   .build-step-meta { font-family: ${THEME.fontMono}; font-size: 10px; text-align: right; }

//   /* ── RBAC matrix ── */
//   .rbac-table {
//     width: 100%;
//     border-collapse: collapse;
//   }

//   .rbac-table th {
//     padding: 8px 12px;
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     letter-spacing: 0.1em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//     border-bottom: 1px solid ${THEME.border};
//     background: ${THEME.surfaceAlt};
//     text-align: center;
//   }

//   .rbac-table th:first-child { text-align: left; }

//   .rbac-table td {
//     padding: 7px 12px;
//     border-bottom: 1px solid ${THEME.border};
//     text-align: center;
//     font-size: 12px;
//   }

//   .rbac-table td:first-child {
//     text-align: left;
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     color: ${THEME.textSecondary};
//   }

//   .rbac-table tr:last-child td { border-bottom: none; }

//   .check-yes { color: ${THEME.green}; font-size: 13px; }
//   .check-no { color: ${THEME.textMuted}; font-size: 10px; }
//   .check-partial { color: ${THEME.amber}; font-size: 13px; }

//   /* ── Network IPAM ── */
//   .cidr-block {
//     display: flex;
//     flex-direction: column;
//     gap: 4px;
//     margin-bottom: 10px;
//   }

//   .cidr-header {
//     display: flex;
//     align-items: center;
//     gap: 8px;
//     font-family: ${THEME.fontMono};
//     font-size: 11px;
//     color: ${THEME.textPrimary};
//   }

//   .cidr-usage-bar {
//     height: 8px;
//     background: ${THEME.surfaceAlt};
//     border-radius: 4px;
//     overflow: hidden;
//   }

//   .cidr-fill { height: 100%; border-radius: 4px; }
//   .cidr-meta { font-family: ${THEME.fontMono}; font-size: 9px; color: ${THEME.textMuted}; display: flex; justify-content: space-between; }

//   /* ── Topology mini-map ── */
//   .topology-wrap {
//     position: relative;
//     height: 200px;
//     background: ${THEME.surfaceAlt};
//     border-radius: 6px;
//     overflow: hidden;
//     display: flex;
//     align-items: center;
//     justify-content: center;
//   }

//   .topo-node {
//     position: absolute;
//     display: flex;
//     flex-direction: column;
//     align-items: center;
//     gap: 3px;
//   }

//   .topo-icon {
//     width: 36px;
//     height: 36px;
//     border-radius: 6px;
//     display: flex;
//     align-items: center;
//     justify-content: center;
//     font-size: 16px;
//     border: 1px solid ${THEME.border};
//   }

//   .topo-label {
//     font-family: ${THEME.fontMono};
//     font-size: 8px;
//     color: ${THEME.textMuted};
//     text-align: center;
//     letter-spacing: 0.05em;
//   }

//   .topo-line {
//     position: absolute;
//     background: ${THEME.border};
//     transform-origin: left center;
//     height: 1px;
//     pointer-events: none;
//   }

//   /* ── Search bar ── */
//   .search-input {
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 4px;
//     padding: 5px 10px;
//     font-family: ${THEME.fontMono};
//     font-size: 11px;
//     color: ${THEME.textPrimary};
//     outline: none;
//     width: 220px;
//     transition: border-color 0.15s;
//   }

//   .search-input:focus { border-color: ${THEME.accent}; }
//   .search-input::placeholder { color: ${THEME.textMuted}; }

//   /* ── Tag pill ── */
//   .tag-pill {
//     display: inline-flex;
//     font-family: ${THEME.fontMono};
//     font-size: 9px;
//     padding: 1px 6px;
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 3px;
//     color: ${THEME.textMuted};
//     letter-spacing: 0.05em;
//   }

//   /* ── Wizard / New Landing Zone ── */
//   .wizard-steps {
//     display: flex;
//     gap: 0;
//     border-bottom: 1px solid ${THEME.border};
//     padding: 0 16px;
//   }

//   .wizard-step {
//     display: flex;
//     align-items: center;
//     gap: 6px;
//     padding: 10px 16px;
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     letter-spacing: 0.05em;
//     color: ${THEME.textMuted};
//     border-bottom: 2px solid transparent;
//     margin-bottom: -1px;
//   }

//   .wizard-step.done { color: ${THEME.green}; border-bottom-color: ${THEME.green}; }
//   .wizard-step.active { color: ${THEME.accent}; border-bottom-color: ${THEME.accent}; }

//   .wizard-step-num {
//     width: 18px;
//     height: 18px;
//     border-radius: 50%;
//     display: flex;
//     align-items: center;
//     justify-content: center;
//     font-size: 9px;
//     font-weight: 700;
//     flex-shrink: 0;
//   }

//   .wizard-step.done .wizard-step-num { background: ${THEME.greenDim}; color: ${THEME.green}; border: 1px solid rgba(16,185,129,0.3); }
//   .wizard-step.active .wizard-step-num { background: ${THEME.accentGlow}; color: ${THEME.accent}; border: 1px solid rgba(0,102,255,0.3); }
//   .wizard-step:not(.done):not(.active) .wizard-step-num { background: ${THEME.surfaceAlt}; border: 1px solid ${THEME.border}; }

//   .form-group { display: flex; flex-direction: column; gap: 5px; margin-bottom: 14px; }

//   .form-label {
//     font-family: ${THEME.fontMono};
//     font-size: 10px;
//     letter-spacing: 0.1em;
//     text-transform: uppercase;
//     color: ${THEME.textMuted};
//   }

//   .form-input {
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 4px;
//     padding: 7px 10px;
//     font-family: ${THEME.fontMono};
//     font-size: 12px;
//     color: ${THEME.textPrimary};
//     outline: none;
//     transition: border-color 0.15s;
//     width: 100%;
//   }

//   .form-input:focus { border-color: ${THEME.accent}; }

//   .form-select {
//     background: ${THEME.surfaceAlt};
//     border: 1px solid ${THEME.border};
//     border-radius: 4px;
//     padding: 7px 10px;
//     font-family: ${THEME.fontMono};
//     font-size: 12px;
//     color: ${THEME.textPrimary};
//     outline: none;
//     width: 100%;
//     cursor: pointer;
//   }

//   .blueprint-grid {
//     display: grid;
//     grid-template-columns: repeat(3, 1fr);
//     gap: 10px;
//     padding: 16px;
//   }

//   .blueprint-card {
//     background: ${THEME.surfaceAlt};
//     border: 2px solid ${THEME.border};
//     border-radius: 6px;
//     padding: 14px;
//     cursor: pointer;
//     transition: all 0.15s;
//   }

//   .blueprint-card:hover { border-color: ${THEME.accent}; }
//   .blueprint-card.selected { border-color: ${THEME.accent}; background: ${THEME.accentGlow}; }

//   .blueprint-icon { font-size: 24px; margin-bottom: 6px; }
//   .blueprint-name { font-family: ${THEME.fontDisplay}; font-size: 12px; font-weight: 600; color: ${THEME.textPrimary}; margin-bottom: 3px; }
//   .blueprint-desc { font-size: 11px; color: ${THEME.textMuted}; }

//   .security-tag-row { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px; }

//   /* ── Scrollable inner ── */
//   .scrollable { overflow-y: auto; }

//   /* ── Audit log ── */
//   .audit-row {
//     display: grid;
//     grid-template-columns: 90px 120px 1fr 80px 70px;
//     gap: 10px;
//     padding: 8px 16px;
//     border-bottom: 1px solid ${THEME.border};
//     font-size: 11.5px;
//     align-items: center;
//     transition: background 0.12s;
//     cursor: pointer;
//   }

//   .audit-row:hover { background: ${THEME.surfaceAlt}; }

//   .audit-time { font-family: ${THEME.fontMono}; font-size: 10px; color: ${THEME.textMuted}; }
//   .audit-actor { font-family: ${THEME.fontMono}; font-size: 10px; color: ${THEME.textSecondary}; }
//   .audit-action { color: ${THEME.textPrimary}; }
//   .audit-result { font-family: ${THEME.fontMono}; font-size: 9px; }
//   .audit-ip { font-family: ${THEME.fontMono}; font-size: 10px; color: ${THEME.textMuted}; }

//   /* ── Responsive clamp ── */
//   @media (max-width: 1400px) {
//     .kpi-grid { grid-template-columns: repeat(3, 1fr); }
//     .grid-3 { grid-template-columns: 1fr 1fr; }
//   }
// `;

// // ─── Icons (inline SVG) ────────────────────────────────────────────────────────
// const Icon = ({ name, size = 15, color = "currentColor" }) => {
//   const paths = {
//     dashboard: "M3 3h8v8H3zm10 0h8v8h-8zM3 13h8v8H3zm10 0h8v8h-8z",
//     shield: "M12 2L3 7v6c0 5 9 10 9 10s9-5 9-10V7L12 2z",
//     cloud: "M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9z",
//     rocket: "M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z M12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z",
//     git: "M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.403 5.403 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4",
//     cog: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z",
//     dollar: "M12 1v22M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6",
//     eye: "M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
//     list: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
//     image: "M21 9l-9-7-9 7v11a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2z M9 22V12h6v10",
//     network: "M6 3h12l3 9-9 9-9-9 3-9z",
//     bell: "M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9M13.73 21a2 2 0 0 1-3.46 0",
//     user: "M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
//     check: "M20 6 9 17l-5-5",
//     x: "M18 6 6 18M6 6l12 12",
//     warn: "M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z M12 9v4M12 17h.01",
//     info: "M12 16v-4M12 8h.01 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z",
//     refresh: "M23 4v6h-6 M1 20v-6h6 M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15",
//     zap: "M13 2 3 14h9l-1 8 10-12h-9l1-8z",
//     lock: "M19 11H5a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7a2 2 0 0 0-2-2z M7 11V7a5 5 0 0 1 10 0v4",
//     tag: "M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z M7 7h.01",
//     file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6M16 13H8M16 17H8M10 9H8",
//     chart: "M18 20V10M12 20V4M6 20v-6",
//     search: "M21 21l-6-6m2-5a7 7 0 1 1-14 0 7 7 0 0 1 14 0z",
//     plus: "M12 5v14M5 12h14",
//     download: "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3",
//     external: "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6M15 3h6v6M10 14 21 3",
//   };

//   return (
//     <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
//       stroke={color} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"
//       style={{ flexShrink: 0 }}>
//       <path d={paths[name] || ""} />
//     </svg>
//   );
// };

// // ─── Data ─────────────────────────────────────────────────────────────────────

// const NAV = [
//   {
//     section: "PLATFORM",
//     items: [
//       { id: "dashboard", icon: "dashboard", label: "Command Center" },
//       { id: "compliance", icon: "shield", label: "Compliance & Risk", badge: "14", badgeType: "err" },
//       { id: "landingzones", icon: "cloud", label: "Landing Zones", badge: "OK", badgeType: "ok" },
//       { id: "pipeline", icon: "zap", label: "CI/CD Pipelines" },
//     ],
//   },
//   {
//     section: "GOVERNANCE",
//     items: [
//       { id: "terraform", icon: "file", label: "IaC Generator" },
//       { id: "itsm", icon: "list", label: "Change Management", badge: "3", badgeType: "warn" },
//       { id: "goldenimage", icon: "image", label: "Golden Images" },
//       { id: "finops", icon: "dollar", label: "FinOps & Cost" },
//     ],
//   },
//   {
//     section: "SECURITY",
//     items: [
//       { id: "rbac", icon: "lock", label: "Identity & RBAC" },
//       { id: "audit", icon: "eye", label: "Audit Logs" },
//       { id: "network", icon: "network", label: "Network & IPAM" },
//       { id: "assets", icon: "tag", label: "CMDB / Assets" },
//     ],
//   },
// ];

// const FINDINGS = [
//   { id: "CVE-2024-3891", sev: "critical", title: "MFA not enforced on 4 IAM accounts in AWS us-east-1", resource: "aws://iam/accounts", env: "PROD", cloud: "aws", framework: "CIS 1.10", age: "2h" },
//   { id: "POL-0042", sev: "high", title: "S3 bucket public ACL detected — data exfiltration risk", resource: "aws://s3/data-archive-prod", env: "PROD", cloud: "aws", framework: "NIST AC-3", age: "6h" },
//   { id: "POL-0091", sev: "high", title: "Azure Key Vault soft-delete disabled on 2 vaults", resource: "azure://keyvault/kv-app-001", env: "PROD", cloud: "azure", framework: "CIS 8.4", age: "12h" },
//   { id: "POL-0107", sev: "medium", title: "GCP service account with editor role assigned", resource: "gcp://iam/sa-deploy@project", env: "STAGING", cloud: "gcp", framework: "NIST AC-6", age: "1d" },
//   { id: "DRF-0023", sev: "medium", title: "Terraform drift detected — security group rule added manually", resource: "aws://ec2/sg-0a1b2c3d4e", env: "PROD", cloud: "aws", framework: "SOC2 CC6", age: "3h" },
//   { id: "COST-011", sev: "low", title: "19 untagged resources violating mandatory tagging policy", resource: "multi-cloud", env: "ALL", cloud: "gcp", framework: "FinOps P1", age: "2d" },
// ];

// const EVENTS = [
//   { time: "13:42", type: "ok", text: <><strong>Pipeline #847</strong> — Landing zone PROD-AWS-US-EAST passed all compliance gates</> },
//   { time: "13:38", type: "warn", text: <><strong>Drift detected</strong> — sg-0a1b2c3d4e in aws/us-east-1 diverged from Terraform state</> },
//   { time: "13:21", type: "info", text: <><strong>CHG-204891</strong> approved by Jane Doe — deploying GCP landing zone blueprint v2.4</> },
//   { time: "12:55", text: <><strong>Golden image</strong> ubuntu-22-cis-v3.1 passed CIS hardening scan (Score: 98.4%)</>, type: "ok" },
//   { time: "12:30", text: <><strong>SIEM alert forwarded</strong> — failed login attempt x5 on api-gateway from 185.220.x.x</>, type: "err" },
//   { time: "12:18", text: <><strong>Policy update</strong> — NIST_AC-3_S3_PUBLIC_BLOCK v2 deployed to all environments</>, type: "info" },
//   { time: "11:50", text: <><strong>Budget alert</strong> — AWS account 014-prod approaching 85% of $50k monthly threshold</>, type: "warn" },
// ];

// const RESOURCES = [
//   { name: "vpc-prod-us-east-1", type: "VPC", cloud: "aws", env: "PROD", region: "us-east-1", drift: false, tags: "12/12" },
//   { name: "aks-cluster-westeu", type: "Kubernetes", cloud: "azure", env: "PROD", region: "westeurope", drift: false, tags: "10/10" },
//   { name: "gke-prod-eu-west1", type: "Kubernetes", cloud: "gcp", env: "PROD", region: "eu-west1", drift: true, tags: "8/10" },
//   { name: "rds-aurora-primary", type: "RDS", cloud: "aws", env: "PROD", region: "us-east-1", drift: false, tags: "10/10" },
//   { name: "sg-api-gateway-prod", type: "SecurityGroup", cloud: "aws", env: "PROD", region: "us-east-1", drift: true, tags: "12/12" },
//   { name: "storage-account-eu", type: "Storage", cloud: "azure", env: "STAGING", region: "northeurope", drift: false, tags: "9/10" },
// ];

// const PIPELINES = [
//   { id: "pipe-847", name: "PROD-AWS-Landing-Zone-v2.1.3", stages: ["done","done","done","done","done","running","pending","pending"] },
//   { id: "pipe-846", name: "STAGING-GCP-Workload-Deploy", stages: ["done","done","done","failed","blocked","blocked","blocked","blocked"] },
//   { id: "pipe-845", name: "DEV-Azure-Network-Refresh", stages: ["done","done","done","done","done","done","done","done"] },
// ];

// const STAGE_DEFS = [
//   { name: "Source\nCheckout", icon: "🔀" },
//   { name: "Secrets\nScan", icon: "🔑" },
//   { name: "SAST\nAnalysis", icon: "🔬" },
//   { name: "Policy\nGate", icon: "📋" },
//   { name: "Terraform\nPlan", icon: "📐" },
//   { name: "Approval\nGate", icon: "✅" },
//   { name: "Terraform\nApply", icon: "🚀" },
//   { name: "Drift\nCheck", icon: "🔄" },
// ];

// const SPEND_DATA = [
//   { service: "Compute", pct: 42, amt: "$21,420", color: THEME.accent },
//   { service: "Storage", pct: 18, amt: "$9,180", color: THEME.teal },
//   { service: "Network", pct: 15, amt: "$7,650", color: THEME.purple },
//   { service: "Database", pct: 12, amt: "$6,120", color: THEME.amber },
//   { service: "Security", pct: 8, amt: "$4,080", color: THEME.green },
//   { service: "Other", pct: 5, amt: "$2,550", color: THEME.textMuted },
// ];

// const FRAMEWORKS = [
//   { name: "CIS v8", pct: 94, color: THEME.green },
//   { name: "NIST 800-53", pct: 87, color: THEME.teal },
//   { name: "ISO 27001", pct: 91, color: THEME.accent },
//   { name: "SOC 2", pct: 89, color: THEME.purple },
//   { name: "PCI-DSS", pct: 76, color: THEME.amber },
// ];

// const CHANGE_RECORDS = [
//   { id: "CHG-204893", title: "Deploy GCP Shared VPC blueprint v2.4", env: "PROD", status: "pending", requestor: "A.Kumar", due: "2h" },
//   { id: "CHG-204891", title: "Rotate AWS KMS keys — quarterly cycle", env: "PROD", status: "approved", requestor: "T.Zhao", due: "30m" },
//   { id: "CHG-204887", title: "Scale AKS node pool — capacity event", env: "PROD", status: "inprogress", requestor: "M.Fischer", due: "now" },
//   { id: "CHG-204879", title: "Update S3 bucket policy — add DLP tag", env: "STAGING", status: "approved", requestor: "L.Park", due: "4h" },
//   { id: "CHG-204871", title: "Deprecate legacy peering — EU network", env: "PROD", status: "rejected", requestor: "B.Jones", due: "—" },
// ];

// const IMAGE_STEPS = [
//   { name: "Base OS Selection", detail: "ubuntu-22.04-lts — AWS/Azure/GCP", status: "done", meta: "✓ Done" },
//   { name: "Packer Build", detail: "packer build ubuntu-22-cis.pkr.hcl", status: "done", meta: "✓ 18m 34s" },
//   { name: "Ansible Hardening", detail: "CIS L2 + enterprise-baseline.yml", status: "active", meta: "⏳ Running" },
//   { name: "Vulnerability Scan", detail: "Trivy + Qualys — CRITICAL threshold", status: "pending", meta: "Queued" },
//   { name: "Compliance Score", detail: "CIS-CAT Pro assessment", status: "pending", meta: "Queued" },
//   { name: "Approval Gate", detail: "Security lead + platform owner", status: "pending", meta: "Waiting" },
//   { name: "Publish to Registry", detail: "Push to AMI + Azure Image + GCP Image", status: "pending", meta: "Waiting" },
//   { name: "CMDB Registration", detail: "Asset record + tag enforcement", status: "pending", meta: "Waiting" },
// ];

// const AUDIT_ROWS = [
//   { time: "13:42:07", actor: "svc-terraform@p", action: "APPLY landing-zone-aws-us-east-1 v2.1.3 [84 resources]", result: "SUCCESS", ip: "10.0.0.45" },
//   { time: "13:38:22", actor: "jane.doe@corp", action: "APPROVE CHG-204891 — AWS KMS key rotation", result: "SUCCESS", ip: "192.168.1.10" },
//   { time: "13:30:14", actor: "svc-policy@p", action: "POLICY_DENY aws://s3/archive — public-acl violation", result: "BLOCKED", ip: "10.0.0.12" },
//   { time: "13:21:09", actor: "alex.kumar@corp", action: "CREATE LandingZone gcp-eu-west1-prod [blueprint v2.4]", result: "PENDING", ip: "10.0.2.55" },
//   { time: "12:55:33", actor: "svc-scan@p", action: "SCAN golden-image ubuntu-22-cis-v3.1 [CIS assessment]", result: "PASS", ip: "10.0.0.98" },
//   { time: "12:30:01", actor: "SIEM-forward", action: "ALERT brute-force detected — api-gw-prod — 185.220.x.x", result: "ESCALATED", ip: "external" },
//   { time: "12:18:47", actor: "tom.zhao@corp", action: "UPDATE policy NIST_AC3_S3_PUBLIC_BLOCK version 2", result: "SUCCESS", ip: "192.168.1.22" },
// ];

// const CIDR_DATA = [
//   { name: "AWS US-EAST-1", cidr: "10.0.0.0/16", used: 68, subnets: 12, color: "#FF9900" },
//   { name: "AWS EU-WEST-1", cidr: "10.1.0.0/16", used: 34, subnets: 6, color: "#FF9900" },
//   { name: "Azure West-EU", cidr: "10.2.0.0/16", used: 51, subnets: 9, color: "#0078D4" },
//   { name: "GCP EU-WEST1", cidr: "10.3.0.0/16", used: 23, subnets: 4, color: "#34A853" },
// ];

// // ─── Sub-views ────────────────────────────────────────────────────────────────

// const Dashboard = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     {/* KPI Row */}
//     <div className="kpi-grid">
//       {[
//         { label: "Compliance Score", value: "87%", delta: "+2.1%", dir: "up", color: THEME.green },
//         { label: "Active Resources", value: "2,841", delta: "+38", dir: "up", color: THEME.accent },
//         { label: "Open Findings", value: "14", delta: "-6", dir: "up", color: THEME.red },
//         { label: "Drift Detected", value: "2", delta: "same", dir: "neutral", color: THEME.amber },
//         { label: "Monthly Spend", value: "$51k", delta: "+8%", dir: "down", color: THEME.textPrimary },
//         { label: "Pipelines Today", value: "47", delta: "3 failed", dir: "down", color: THEME.purple },
//       ].map(k => (
//         <div className="kpi-tile" key={k.label}>
//           <div className="kpi-label">{k.label}</div>
//           <div className="kpi-value" style={{ color: k.color }}>{k.value}</div>
//           <div className={`kpi-delta ${k.dir}`}>
//             {k.dir === "up" ? "▲" : k.dir === "down" ? "▼" : "—"} {k.delta}
//           </div>
//         </div>
//       ))}
//     </div>

//     {/* Middle row */}
//     <div className="grid-2-1">
//       {/* Event Feed */}
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />Platform Event Stream</div>
//           <div className="card-actions">
//             <button className="btn btn-ghost"><Icon name="refresh" size={11} /> Refresh</button>
//           </div>
//         </div>
//         <div className="event-feed">
//           {EVENTS.map((e, i) => (
//             <div className="event-item" key={i}>
//               <div className="event-time">{e.time}</div>
//               <div className={`event-icon ${e.type}`}>
//                 {e.type === "ok" ? "✓" : e.type === "warn" ? "!" : e.type === "err" ? "✕" : "i"}
//               </div>
//               <div className="event-text">{e.text}</div>
//             </div>
//           ))}
//         </div>
//       </div>

//       {/* Compliance rings */}
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" style={{ background: THEME.green }} />Compliance Score</div>
//         </div>
//         <div className="compliance-ring-wrap">
//           <svg width="120" height="120" viewBox="0 0 120 120">
//             <circle cx="60" cy="60" r="50" fill="none" stroke={THEME.border} strokeWidth="10" />
//             <circle cx="60" cy="60" r="50" fill="none" stroke={THEME.green} strokeWidth="10"
//               strokeDasharray={`${2 * Math.PI * 50 * 0.87} ${2 * Math.PI * 50 * 0.13}`}
//               strokeLinecap="round"
//               transform="rotate(-90 60 60)" />
//             <text x="60" y="65" textAnchor="middle" fill={THEME.green}
//               style={{ fontFamily: THEME.fontDisplay, fontSize: 22, fontWeight: 700 }}>87%</text>
//           </svg>
//           <div className="ring-label">Overall Posture</div>
//         </div>
//         <div style={{ padding: "0 16px 16px" }}>
//           <div className="framework-bar-wrap">
//             {FRAMEWORKS.map(f => (
//               <div className="framework-row" key={f.name}>
//                 <div className="framework-name">{f.name}</div>
//                 <div className="bar-track">
//                   <div className="bar-fill" style={{ width: f.pct + "%", background: f.color }} />
//                 </div>
//                 <div className="bar-pct" style={{ color: f.color }}>{f.pct}%</div>
//               </div>
//             ))}
//           </div>
//         </div>
//       </div>
//     </div>

//     {/* Findings */}
//     <div className="card">
//       <div className="card-header">
//         <div className="card-title"><div className="card-title-dot" style={{ background: THEME.red }} />Security & Compliance Findings</div>
//         <div className="card-actions">
//           <input className="search-input" placeholder="Search findings…" />
//           <button className="btn btn-ghost"><Icon name="download" size={11} /> Export</button>
//           <button className="btn btn-primary"><Icon name="plus" size={11} /> New Exception</button>
//         </div>
//       </div>
//       <div className="finding-list">
//         {FINDINGS.map(f => (
//           <div className="finding-row" key={f.id}>
//             <span className={`severity-chip sev-${f.sev}`}>{f.sev}</span>
//             <div className="finding-content">
//               <div className="finding-title">{f.title}</div>
//               <div className="finding-meta">
//                 <span>🔑 {f.id}</span>
//                 <span>📋 {f.framework}</span>
//                 <span className={`cloud-tag cloud-${f.cloud}`}>{f.cloud.toUpperCase()}</span>
//                 <span>🌍 {f.resource}</span>
//                 <span>⏱ {f.age} ago</span>
//               </div>
//             </div>
//             <div className="finding-actions">
//               <button className="btn btn-ghost">Suppress</button>
//               <button className="btn btn-primary">Remediate</button>
//             </div>
//           </div>
//         ))}
//       </div>
//     </div>
//   </div>
// );

// const LandingZones = () => {
//   const [wizStep, setWizStep] = useState(1);
//   const [selectedBP, setSelectedBP] = useState("hub-spoke");
//   const [activeTab, setActiveTab] = useState("provision");

//   return (
//     <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//       <div className="card">
//         <div className="tab-bar">
//           {["provision", "inventory", "topology"].map(t => (
//             <button key={t} className={`tab-btn ${activeTab === t ? "active" : ""}`}
//               onClick={() => setActiveTab(t)}>
//               {t.charAt(0).toUpperCase() + t.slice(1)}
//             </button>
//           ))}
//         </div>

//         {activeTab === "provision" && (
//           <>
//             <div className="wizard-steps">
//               {["Provider", "Blueprint", "Identity", "Network", "Security", "Review"].map((s, i) => {
//                 const state = i + 1 < wizStep ? "done" : i + 1 === wizStep ? "active" : "";
//                 return (
//                   <div key={s} className={`wizard-step ${state}`} onClick={() => setWizStep(i + 1)} style={{ cursor: "pointer" }}>
//                     <div className="wizard-step-num">{i + 1 < wizStep ? "✓" : i + 1}</div>
//                     {s}
//                   </div>
//                 );
//               })}
//             </div>

//             {wizStep === 1 && (
//               <div style={{ padding: 20 }}>
//                 <div style={{ fontFamily: THEME.fontDisplay, fontSize: 13, color: THEME.textPrimary, marginBottom: 16, letterSpacing: "0.05em" }}>
//                   SELECT CLOUD PROVIDER(S)
//                 </div>
//                 <div className="grid-3" style={{ marginBottom: 20 }}>
//                   {[
//                     { id: "aws", emoji: "🟠", name: "Amazon Web Services", detail: "us-east-1, eu-west-1, ap-southeast-1" },
//                     { id: "azure", emoji: "🔵", name: "Microsoft Azure", detail: "westeurope, eastus, southeastasia" },
//                     { id: "gcp", emoji: "🟢", name: "Google Cloud Platform", detail: "eu-west1, us-central1, asia-east1" },
//                   ].map(p => (
//                     <div key={p.id} className={`blueprint-card ${selectedBP === p.id ? "selected" : ""}`}
//                       onClick={() => setSelectedBP(p.id)}>
//                       <div className="blueprint-icon">{p.emoji}</div>
//                       <div className="blueprint-name">{p.name}</div>
//                       <div className="blueprint-desc">{p.detail}</div>
//                     </div>
//                   ))}
//                 </div>
//                 <div className="grid-2" style={{ marginBottom: 20 }}>
//                   <div className="form-group">
//                     <label className="form-label">Environment</label>
//                     <select className="form-select">
//                       <option>Production</option>
//                       <option>Staging</option>
//                       <option>Development</option>
//                     </select>
//                   </div>
//                   <div className="form-group">
//                     <label className="form-label">Business Unit</label>
//                     <select className="form-select">
//                       <option>Platform Engineering</option>
//                       <option>Application Development</option>
//                       <option>Data & Analytics</option>
//                     </select>
//                   </div>
//                 </div>
//                 <button className="btn btn-primary" onClick={() => setWizStep(2)}>
//                   Next → Select Blueprint
//                 </button>
//               </div>
//             )}

//             {wizStep === 2 && (
//               <>
//                 <div style={{ padding: "16px 16px 0", fontFamily: THEME.fontDisplay, fontSize: 13, color: THEME.textPrimary, letterSpacing: "0.05em" }}>
//                   SELECT LANDING ZONE BLUEPRINT
//                 </div>
//                 <div className="blueprint-grid">
//                   {[
//                     { id: "hub-spoke", emoji: "🕸", name: "Hub & Spoke", desc: "Centralised egress, shared services, VPN gateway", tags: ["CIS L2", "NIST", "SOC2"] },
//                     { id: "flat", emoji: "🗂", name: "Flat Network", desc: "Single-tier, minimal segmentation for dev workloads", tags: ["CIS L1"] },
//                     { id: "zero-trust", emoji: "🔒", name: "Zero Trust", desc: "mTLS, micro-segmentation, identity-first access", tags: ["CIS L2", "PCI-DSS", "NIST"] },
//                     { id: "dmz", emoji: "🛡", name: "DMZ + Perimeter", desc: "Dual-firewall, internet-facing workload isolation", tags: ["CIS L2", "PCI-DSS"] },
//                     { id: "air-gap", emoji: "🚪", name: "Air-Gapped", desc: "No public internet access, private endpoints only", tags: ["IL4", "FEDRAMP"] },
//                     { id: "landing", emoji: "✈", name: "AWS Control Tower", desc: "AWS-native multi-account with SCPs and guardrails", tags: ["AWS", "CIS"] },
//                   ].map(b => (
//                     <div key={b.id} className={`blueprint-card ${selectedBP === b.id ? "selected" : ""}`}
//                       onClick={() => setSelectedBP(b.id)}>
//                       <div className="blueprint-icon">{b.emoji}</div>
//                       <div className="blueprint-name">{b.name}</div>
//                       <div className="blueprint-desc">{b.desc}</div>
//                       <div className="security-tag-row">
//                         {b.tags.map(t => <span className="tag-pill" key={t}>{t}</span>)}
//                       </div>
//                     </div>
//                   ))}
//                 </div>
//                 <div style={{ padding: "0 16px 16px", display: "flex", gap: 8 }}>
//                   <button className="btn btn-ghost" onClick={() => setWizStep(1)}>← Back</button>
//                   <button className="btn btn-primary" onClick={() => setWizStep(3)}>Next → Identity →</button>
//                 </div>
//               </>
//             )}

//             {wizStep >= 3 && (
//               <div style={{ padding: 20 }}>
//                 <div style={{ fontFamily: THEME.fontDisplay, fontSize: 13, color: THEME.textPrimary, letterSpacing: "0.05em", marginBottom: 16 }}>
//                   {wizStep === 3 ? "IDENTITY & ACCESS BASELINE" : wizStep === 4 ? "NETWORK BASELINE" : wizStep === 5 ? "SECURITY BASELINE" : "REVIEW & GENERATE"}
//                 </div>
//                 {wizStep === 3 && (
//                   <div className="grid-2">
//                     <div>
//                       {[["Identity Provider", "Azure AD / Entra ID"], ["SSO Protocol", "SAML 2.0 + OIDC"], ["MFA Enforcement", "Required — All Users"], ["Privileged Access", "Just-in-Time via PIM"]].map(([l, v]) => (
//                         <div className="form-group" key={l}>
//                           <label className="form-label">{l}</label>
//                           <input className="form-input" defaultValue={v} />
//                         </div>
//                       ))}
//                     </div>
//                     <div>
//                       {[["Break-Glass Account", "Enabled (monitored)"], ["Session Timeout", "8 hours"], ["Audit Logging", "SIEM integrated"], ["RBAC Model", "Least-Privilege + SoD"]].map(([l, v]) => (
//                         <div className="form-group" key={l}>
//                           <label className="form-label">{l}</label>
//                           <input className="form-input" defaultValue={v} />
//                         </div>
//                       ))}
//                     </div>
//                   </div>
//                 )}
//                 {wizStep === 4 && (
//                   <div className="grid-2">
//                     <div>
//                       {[["CIDR Block", "10.4.0.0/16"], ["Availability Zones", "3 (primary + DR)"], ["Private Subnets", "3 (app + data + mgmt)"], ["Public Subnets", "1 (DMZ only)"]].map(([l, v]) => (
//                         <div className="form-group" key={l}>
//                           <label className="form-label">{l}</label>
//                           <input className="form-input" defaultValue={v} />
//                         </div>
//                       ))}
//                     </div>
//                     <div>
//                       {[["Egress Control", "Centralised NAT Gateway"], ["Transit Connectivity", "Transit Gateway / vWAN"], ["DNS", "Route53 / Private DNS"], ["Flow Logs", "VPC Flow → S3 + SIEM"]].map(([l, v]) => (
//                         <div className="form-group" key={l}>
//                           <label className="form-label">{l}</label>
//                           <input className="form-input" defaultValue={v} />
//                         </div>
//                       ))}
//                     </div>
//                   </div>
//                 )}
//                 {wizStep === 5 && (
//                   <div className="grid-2">
//                     <div>
//                       {[["Encryption at Rest", "AES-256 / CMK (KMS/Key Vault)"], ["Encryption in Transit", "TLS 1.2+ enforced (TLS 1.3 preferred)"], ["Key Management", "HSM-backed CMK, 90-day rotation"], ["Secrets Store", "Vault / AWS Secrets Manager"]].map(([l, v]) => (
//                         <div className="form-group" key={l}>
//                           <label className="form-label">{l}</label>
//                           <input className="form-input" defaultValue={v} />
//                         </div>
//                       ))}
//                     </div>
//                     <div>
//                       {[["CSPM", "Defender for Cloud / Security Hub"], ["Vulnerability Scanning", "Qualys / Inspector"], ["WAF / DDoS", "AWS Shield Advanced + WAF"], ["Compliance Framework", "CIS L2 + NIST 800-53"]].map(([l, v]) => (
//                         <div className="form-group" key={l}>
//                           <label className="form-label">{l}</label>
//                           <input className="form-input" defaultValue={v} />
//                         </div>
//                       ))}
//                     </div>
//                   </div>
//                 )}
//                 {wizStep === 6 && (
//                   <div>
//                     <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 10, marginBottom: 16 }}>
//                       {[
//                         ["Provider", "Amazon Web Services"],
//                         ["Blueprint", selectedBP.replace("-", " ").toUpperCase()],
//                         ["Environment", "Production"],
//                         ["CIDR", "10.4.0.0/16"],
//                         ["Identity", "Azure AD / JIT PIM"],
//                         ["Frameworks", "CIS L2, NIST, SOC2"],
//                       ].map(([k, v]) => (
//                         <div className="cost-tile" key={k}>
//                           <div className="cost-tile-label">{k}</div>
//                           <div style={{ fontFamily: THEME.fontMono, fontSize: 12, color: THEME.textPrimary }}>{v}</div>
//                         </div>
//                       ))}
//                     </div>
//                     <button className="btn btn-primary" style={{ fontSize: 12, padding: "8px 20px" }}>
//                       ⚡ Generate Terraform + Pipeline + Policy Gates
//                     </button>
//                   </div>
//                 )}
//                 <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
//                   <button className="btn btn-ghost" onClick={() => setWizStep(w => Math.max(1, w - 1))}>← Back</button>
//                   {wizStep < 6 && <button className="btn btn-primary" onClick={() => setWizStep(w => Math.min(6, w + 1))}>Next →</button>}
//                 </div>
//               </div>
//             )}
//           </>
//         )}

//         {activeTab === "inventory" && (
//           <div>
//             <div style={{ padding: "12px 16px", display: "flex", gap: 8, alignItems: "center", borderBottom: `1px solid ${THEME.border}` }}>
//               <input className="search-input" placeholder="Filter resources…" />
//               <button className="btn btn-ghost"><Icon name="refresh" size={11} /> Sync</button>
//             </div>
//             <table className="resource-table">
//               <thead>
//                 <tr>
//                   <th>Resource Name</th>
//                   <th>Type</th>
//                   <th>Cloud</th>
//                   <th>Region</th>
//                   <th>Env</th>
//                   <th>Tags</th>
//                   <th>Drift</th>
//                   <th>Actions</th>
//                 </tr>
//               </thead>
//               <tbody>
//                 {RESOURCES.map(r => (
//                   <tr key={r.name}>
//                     <td><span className="resource-name">{r.name}</span></td>
//                     <td><span className="resource-type">{r.type}</span></td>
//                     <td><span className={`cloud-tag cloud-${r.cloud}`}>{r.cloud.toUpperCase()}</span></td>
//                     <td style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textSecondary }}>{r.region}</td>
//                     <td><span className="tag-pill">{r.env}</span></td>
//                     <td style={{ fontFamily: THEME.fontMono, fontSize: 10, color: r.tags === "12/12" || r.tags === "10/10" ? THEME.green : THEME.amber }}>{r.tags}</td>
//                     <td><span className={`drift-badge ${r.drift ? "drift-detected" : "drift-none"}`}>{r.drift ? "DRIFT" : "CLEAN"}</span></td>
//                     <td>
//                       <div style={{ display: "flex", gap: 4 }}>
//                         <button className="btn btn-ghost">View</button>
//                         {r.drift && <button className="btn btn-danger">Reconcile</button>}
//                       </div>
//                     </td>
//                   </tr>
//                 ))}
//               </tbody>
//             </table>
//           </div>
//         )}

//         {activeTab === "topology" && (
//           <div style={{ padding: 20 }}>
//             <div style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textMuted, marginBottom: 12 }}>MULTI-CLOUD NETWORK TOPOLOGY — PROD</div>
//             <div className="topology-wrap" style={{ height: 220, position: "relative" }}>
//               {/* Simplified topology visualization */}
//               {[
//                 { x: "50%", y: "20%", icon: "🌐", label: "Internet GW", bg: THEME.accentGlow },
//                 { x: "50%", y: "50%", icon: "🏛", label: "Transit Hub\nCore VPC", bg: THEME.surfaceAlt },
//                 { x: "15%", y: "80%", icon: "🟠", label: "AWS\nus-east-1", bg: "rgba(255,153,0,0.1)" },
//                 { x: "38%", y: "80%", icon: "🔵", label: "Azure\nwest-eu", bg: "rgba(0,120,212,0.1)" },
//                 { x: "62%", y: "80%", icon: "🟢", label: "GCP\neu-west1", bg: "rgba(52,168,83,0.1)" },
//                 { x: "85%", y: "80%", icon: "🔒", label: "On-Prem\nDC / MPLS", bg: THEME.purpleDim },
//               ].map((n, i) => (
//                 <div key={i} style={{
//                   position: "absolute",
//                   left: n.x,
//                   top: n.y,
//                   transform: "translate(-50%, -50%)",
//                   display: "flex",
//                   flexDirection: "column",
//                   alignItems: "center",
//                   gap: 3,
//                 }}>
//                   <div style={{
//                     width: 40, height: 40,
//                     background: n.bg,
//                     border: `1px solid ${THEME.border}`,
//                     borderRadius: 8,
//                     display: "flex",
//                     alignItems: "center",
//                     justifyContent: "center",
//                     fontSize: 18,
//                   }}>
//                     {n.icon}
//                   </div>
//                   <div style={{
//                     fontFamily: THEME.fontMono, fontSize: 8,
//                     color: THEME.textMuted, textAlign: "center",
//                     whiteSpace: "pre",
//                     lineHeight: 1.3,
//                   }}>
//                     {n.label}
//                   </div>
//                 </div>
//               ))}
//               {/* Lines - simplified */}
//               <svg style={{ position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none" }}>
//                 <line x1="50%" y1="25%" x2="50%" y2="44%" stroke={THEME.border} strokeWidth="1" strokeDasharray="4 2" />
//                 <line x1="50%" y1="56%" x2="15%" y2="72%" stroke={THEME.border} strokeWidth="1" strokeDasharray="4 2" />
//                 <line x1="50%" y1="56%" x2="38%" y2="72%" stroke={THEME.border} strokeWidth="1" strokeDasharray="4 2" />
//                 <line x1="50%" y1="56%" x2="62%" y2="72%" stroke={THEME.border} strokeWidth="1" strokeDasharray="4 2" />
//                 <line x1="50%" y1="56%" x2="85%" y2="72%" stroke={THEME.border} strokeWidth="1" strokeDasharray="4 2" />
//               </svg>
//             </div>
//           </div>
//         )}
//       </div>
//     </div>
//   );
// };

// const TerraformEngine = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     <div className="grid-2-1">
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />Generated Terraform — AWS Hub-Spoke v2.1.3</div>
//           <div className="card-actions">
//             <button className="btn btn-ghost"><Icon name="download" size={11} /> Download</button>
//             <button className="btn btn-primary"><Icon name="git" size={11} /> Push to GitLab</button>
//           </div>
//         </div>
//         <div style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}>
//           {[
//             { filename: "main.tf", desc: "Root module, provider config, backend S3" },
//             { filename: "vpc.tf", desc: "VPC, subnets, routing, flow logs" },
//             { filename: "security.tf", desc: "Security groups, NACLs, WAF, Shield" },
//             { filename: "iam.tf", desc: "Roles, policies, instance profiles, SCP" },
//             { filename: "kms.tf", desc: "CMK keys, aliases, key rotation policy" },
//             { filename: "monitoring.tf", desc: "CloudWatch, Security Hub, Config, GuardDuty" },
//           ].map(f => (
//             <div key={f.filename} style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 0", borderBottom: `1px solid ${THEME.border}` }}>
//               <Icon name="file" size={13} color={THEME.teal} />
//               <div style={{ flex: 1 }}>
//                 <div style={{ fontFamily: THEME.fontMono, fontSize: 11, color: THEME.textPrimary }}>{f.filename}</div>
//                 <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted, marginTop: 1 }}>{f.desc}</div>
//               </div>
//               <button className="btn btn-ghost">Preview</button>
//             </div>
//           ))}
//         </div>
//       </div>
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />Compliance Gates</div>
//         </div>
//         <div style={{ padding: 12, display: "flex", flexDirection: "column", gap: 8 }}>
//           {[
//             { label: "tflint", status: "PASS", color: THEME.green },
//             { label: "tfsec", status: "PASS", color: THEME.green },
//             { label: "Checkov", status: "WARN", color: THEME.amber },
//             { label: "OPA Policies", status: "PASS", color: THEME.green },
//             { label: "Sentinel", status: "PASS", color: THEME.green },
//             { label: "KICS Scan", status: "PASS", color: THEME.green },
//           ].map(g => (
//             <div key={g.label} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "6px 8px", background: THEME.surfaceAlt, borderRadius: 4, border: `1px solid ${THEME.border}` }}>
//               <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textSecondary }}>{g.label}</span>
//               <span style={{ fontFamily: THEME.fontMono, fontSize: 9, color: g.color, background: g.color + "18", padding: "2px 8px", borderRadius: 3 }}>{g.status}</span>
//             </div>
//           ))}
//         </div>
//       </div>
//     </div>

//     <div className="card">
//       <div className="card-header">
//         <div className="card-title"><div className="card-title-dot" />vpc.tf — Preview</div>
//         <button className="btn btn-ghost"><Icon name="external" size={11} /> Open full file</button>
//       </div>
//       <div style={{ padding: 16 }}>
//         <div className="code-block">
//           <button className="code-copy-btn">COPY</button>
//           <pre>
//             <span className="tf-comment"># ─── Compliance: CIS AWS 3.x | NIST AC-4 | SOC2 CC6.6 ─────────────────────────
// # Generated by EnterpriseCloudPlatform v2.1.3 — 2026-02-23T13:42:00Z
// # Blueprint: Hub-Spoke | Env: PROD | Account: 014-prod-aws
// </span>{"\n"}
// <span className="tf-keyword">resource</span> <span className="tf-string">"aws_vpc"</span> <span className="tf-string">"hub"</span> {"{"}
//   cidr_block           = <span className="tf-var">var.vpc_cidr</span>
//   enable_dns_hostnames = <span className="tf-keyword">true</span>
//   enable_dns_support   = <span className="tf-keyword">true</span>

//   tags = <span className="tf-keyword">merge</span>(<span className="tf-var">var.mandatory_tags</span>, {"{"}
//     Name            = <span className="tf-string">"${"{"}<span className="tf-var">var.prefix</span>{"}"}-hub-vpc"</span>
//     Classification = <span className="tf-string">"Restricted"</span>
//     Compliance     = <span className="tf-string">"CIS-L2,NIST-800-53,SOC2"</span>
//     ManagedBy      = <span className="tf-string">"terraform"</span>
//     Blueprint      = <span className="tf-string">"hub-spoke-v2.1.3"</span>
//   {"}"})
// {"}"}
// {"\n"}
// <span className="tf-keyword">resource</span> <span className="tf-string">"aws_flow_log"</span> <span className="tf-string">"vpc_flow_all"</span> {"{"}
//   iam_role_arn    = <span className="tf-var">aws_iam_role.flow_log.arn</span>
//   log_destination = <span className="tf-var">aws_s3_bucket.flow_logs.arn</span>
//   traffic_type    = <span className="tf-string">"ALL"</span>
//   vpc_id          = <span className="tf-var">aws_vpc.hub.id</span>

//   <span className="tf-comment"># CIS 3.9 — ensure flow logs enabled for all VPCs</span>
//   destination_options {"{"}
//     file_format = <span className="tf-string">"parquet"</span>
//     hive_compatible_partitions = <span className="tf-keyword">true</span>
//   {"}"}
// {"}"}
// {"\n"}
// <span className="tf-keyword">resource</span> <span className="tf-string">"aws_subnet"</span> <span className="tf-string">"private_app"</span> {"{"}
//   <span className="tf-keyword">for_each</span> = <span className="tf-var">local.azs</span>

//   vpc_id            = <span className="tf-var">aws_vpc.hub.id</span>
//   cidr_block        = <span className="tf-var">cidrsubnet(var.vpc_cidr, 4, each.value.idx)</span>
//   availability_zone = <span className="tf-var">each.key</span>

//   map_public_ip_on_launch = <span className="tf-keyword">false</span>  <span className="tf-comment"># CIS 4.x — no auto-assign public IPs</span>

//   tags = <span className="tf-keyword">merge</span>(<span className="tf-var">var.mandatory_tags</span>, {"{"}
//     Tier = <span className="tf-string">"Private-App"</span>
//   {"}"})
// {"}"}
//           </pre>
//         </div>
//       </div>
//     </div>
//   </div>
// );

// const CiCdPipeline = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     {PIPELINES.map(p => (
//       <div className="card" key={p.id}>
//         <div className="card-header">
//           <div className="card-title">
//             <div className="card-title-dot" style={{
//               background: p.stages.includes("failed") ? THEME.red
//                 : p.stages.includes("running") ? THEME.accent : THEME.green
//             }} />
//             {p.name}
//           </div>
//           <div className="card-actions">
//             <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textMuted }}>#{p.id}</span>
//             {p.stages.includes("failed") && <button className="btn btn-danger">Retry</button>}
//             <button className="btn btn-ghost">Logs</button>
//           </div>
//         </div>
//         <div className="pipeline-stages">
//           {STAGE_DEFS.map((stage, i) => {
//             const st = p.stages[i] || "pending";
//             return (
//               <div key={i} className={`pipeline-stage ${st}`}>
//                 <div className="stage-circle">{stage.icon}</div>
//                 <div className="stage-name">{stage.name}</div>
//                 <div className="stage-status">
//                   {st === "done" ? "✓" : st === "running" ? "…" : st === "failed" ? "✕" : st === "blocked" ? "⊘" : "○"}
//                 </div>
//               </div>
//             );
//           })}
//         </div>
//         {p.stages.includes("failed") && (
//           <div style={{ margin: "0 16px 12px", padding: 10, background: THEME.redDim, border: `1px solid rgba(239,68,68,0.25)`, borderRadius: 4 }}>
//             <div style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.red }}>
//               ✕ POLICY GATE FAILURE — tfsec: HIGH severity finding in security.tf:84 — imdsv2 not enforced on EC2. Pipeline blocked. Fix required before apply.
//             </div>
//           </div>
//         )}
//       </div>
//     ))}

//     <div className="card">
//       <div className="card-header">
//         <div className="card-title"><div className="card-title-dot" />Security Gate Configuration</div>
//       </div>
//       <div style={{ padding: 16 }}>
//         <table className="resource-table">
//           <thead>
//             <tr>
//               <th>Gate</th>
//               <th>Tool</th>
//               <th>Threshold</th>
//               <th>Action on Fail</th>
//               <th>Framework Mapping</th>
//             </tr>
//           </thead>
//           <tbody>
//             {[
//               ["Secrets Detection", "detect-secrets / Gitleaks", "Any secret → FAIL", "Block + alert", "SOC2 CC6.1"],
//               ["SAST Scan", "Semgrep + Bandit", "CRITICAL → FAIL, HIGH → warn", "Block on CRITICAL", "NIST SA-11"],
//               ["IaC Policy", "Checkov + tfsec", "HIGH severity → FAIL", "Block + PR comment", "CIS 1.x"],
//               ["OPA Policy Gate", "Open Policy Agent", "Policy violation → FAIL", "Block", "Custom + NIST"],
//               ["Terraform Plan Approval", "Manual gate", "Requires 2 approvals PROD", "Block until approved", "SOC2 CC8.1"],
//               ["Cost Estimate", "Infracost", "> $5k delta → WARN", "Flag for FinOps review", "FinOps P1"],
//               ["Drift Check Post-Apply", "terraform plan", "Any drift → alert", "Alert SIEM", "SOC2 CC6.8"],
//             ].map(row => (
//               <tr key={row[0]}>
//                 <td style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textSecondary }}>{row[0]}</td>
//                 <td><span className="tag-pill">{row[1]}</span></td>
//                 <td style={{ fontSize: 11, color: THEME.textSecondary }}>{row[2]}</td>
//                 <td><span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.red }}>{row[3]}</span></td>
//                 <td><span className="tag-pill">{row[4]}</span></td>
//               </tr>
//             ))}
//           </tbody>
//         </table>
//       </div>
//     </div>
//   </div>
// );

// const FinOps = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     <div className="kpi-grid">
//       {[
//         { label: "MTD Spend", value: "$51,000", delta: "+8% vs last month", dir: "down", color: THEME.textPrimary },
//         { label: "Forecasted EOM", value: "$74,200", delta: "Budget: $80k", dir: "up", color: THEME.textPrimary },
//         { label: "Savings Opportunities", value: "$9,800", delta: "14 items", dir: "up", color: THEME.green },
//         { label: "Untagged Resources", value: "19", delta: "Policy violation", dir: "down", color: THEME.red },
//         { label: "Committed Use Coverage", value: "71%", delta: "+3% QoQ", dir: "up", color: THEME.teal },
//         { label: "RI Utilization", value: "88%", delta: "-2% from target", dir: "neutral", color: THEME.amber },
//       ].map(k => (
//         <div className="kpi-tile" key={k.label}>
//           <div className="kpi-label">{k.label}</div>
//           <div className="kpi-value" style={{ color: k.color, fontSize: 20 }}>{k.value}</div>
//           <div className={`kpi-delta ${k.dir}`}>{k.delta}</div>
//         </div>
//       ))}
//     </div>

//     <div className="grid-2">
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />Spend by Service</div>
//         </div>
//         <div className="spend-chart">
//           {SPEND_DATA.map(s => (
//             <div className="spend-row" key={s.service}>
//               <div className="spend-service">{s.service}</div>
//               <div className="spend-bar-outer">
//                 <div className="spend-bar-inner" style={{ width: s.pct + "%", background: s.color }} />
//               </div>
//               <div className="spend-amt">{s.amt}</div>
//             </div>
//           ))}
//         </div>
//       </div>

//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />By Cloud Provider</div>
//         </div>
//         <div className="cost-summary-grid">
//           {[
//             { provider: "AWS", spend: "$28,400", pct: "56%", color: "#FF9900" },
//             { provider: "Azure", spend: "$14,100", pct: "28%", color: "#0078D4" },
//             { provider: "GCP", spend: "$8,500", pct: "16%", color: "#34A853" },
//           ].map(c => (
//             <div className="cost-tile" key={c.provider}>
//               <div className="cost-tile-label">{c.provider}</div>
//               <div className="cost-tile-value">{c.spend}</div>
//               <div className="cost-tile-sub">{c.pct} of total</div>
//             </div>
//           ))}
//         </div>
//         <div style={{ padding: "0 16px 16px" }}>
//           <div style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textMuted, marginBottom: 8 }}>TAGGING COMPLIANCE</div>
//           {[
//             { tag: "Environment", pct: 100, color: THEME.green },
//             { tag: "BusinessUnit", pct: 97, color: THEME.green },
//             { tag: "CostCenter", pct: 91, color: THEME.teal },
//             { tag: "DataClass", pct: 84, color: THEME.amber },
//             { tag: "Owner", pct: 76, color: THEME.amber },
//           ].map(t => (
//             <div className="framework-row" key={t.tag} style={{ marginBottom: 6 }}>
//               <div className="framework-name" style={{ width: 90 }}>{t.tag}</div>
//               <div className="bar-track">
//                 <div className="bar-fill" style={{ width: t.pct + "%", background: t.color }} />
//               </div>
//               <div className="bar-pct" style={{ color: t.color }}>{t.pct}%</div>
//             </div>
//           ))}
//         </div>
//       </div>
//     </div>
//   </div>
// );

// const ChangeManagement = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     <div className="card">
//       <div className="card-header">
//         <div className="card-title"><div className="card-title-dot" style={{ background: THEME.amber }} />Change Records — ServiceNow Sync</div>
//         <div className="card-actions">
//           <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.green }}>🔄 Last sync: 30s ago</span>
//           <button className="btn btn-primary"><Icon name="plus" size={11} /> New Change</button>
//         </div>
//       </div>
//       <table className="resource-table">
//         <thead>
//           <tr>
//             <th>Change ID</th>
//             <th>Title</th>
//             <th>Environment</th>
//             <th>Requestor</th>
//             <th>Status</th>
//             <th>Due</th>
//             <th>Actions</th>
//           </tr>
//         </thead>
//         <tbody>
//           {CHANGE_RECORDS.map(c => (
//             <tr key={c.id}>
//               <td><span className="resource-name" style={{ fontSize: 10 }}>{c.id}</span></td>
//               <td style={{ maxWidth: 280, fontSize: 12, color: THEME.textPrimary }}>{c.title}</td>
//               <td><span className="tag-pill">{c.env}</span></td>
//               <td style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textSecondary }}>{c.requestor}</td>
//               <td>
//                 <span className={`status-pill status-${c.status}`}>
//                   {c.status.toUpperCase()}
//                 </span>
//               </td>
//               <td style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textMuted }}>{c.due}</td>
//               <td>
//                 <div style={{ display: "flex", gap: 4 }}>
//                   {c.status === "pending" && <button className="btn btn-success">Approve</button>}
//                   {c.status === "approved" && <button className="btn btn-primary">Deploy</button>}
//                   <button className="btn btn-ghost">View</button>
//                 </div>
//               </td>
//             </tr>
//           ))}
//         </tbody>
//       </table>
//     </div>

//     <div className="grid-2">
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />ITSM Integration Config</div>
//         </div>
//         <div style={{ padding: 16 }}>
//           {[
//             ["ServiceNow URL", "https://corp.service-now.com"],
//             ["Integration Account", "svc-cloudplatform@corp"],
//             ["Auth Method", "OAuth 2.0 Client Credentials"],
//             ["Change Type Required", "Standard + Normal → PROD"],
//             ["Approval Threshold", "2 approvers (Lead + CISO)"],
//             ["Sync Interval", "30 seconds bidirectional"],
//           ].map(([k, v]) => (
//             <div key={k} style={{ display: "flex", justifyContent: "space-between", padding: "7px 0", borderBottom: `1px solid ${THEME.border}` }}>
//               <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textMuted }}>{k}</span>
//               <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textSecondary }}>{v}</span>
//             </div>
//           ))}
//         </div>
//       </div>

//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />Approval Workflow</div>
//         </div>
//         <div style={{ padding: 16, display: "flex", flexDirection: "column", gap: 10 }}>
//           {[
//             { step: "1", label: "Change Submitted", state: "done" },
//             { step: "2", label: "Risk Assessment (automated)", state: "done" },
//             { step: "3", label: "Security Review", state: "done" },
//             { step: "4", label: "Lead Engineer Approval", state: "active" },
//             { step: "5", label: "CISO Approval (HIGH risk)", state: "pending" },
//             { step: "6", label: "ServiceNow CAB Gate", state: "pending" },
//             { step: "7", label: "Pipeline Trigger", state: "pending" },
//           ].map(s => (
//             <div key={s.step} style={{ display: "flex", alignItems: "center", gap: 10 }}>
//               <div className={`step-number ${s.state === "done" ? "step-done" : s.state === "active" ? "step-active" : "step-pending"}`}>
//                 {s.state === "done" ? "✓" : s.step}
//               </div>
//               <span style={{ fontSize: 12, color: s.state === "pending" ? THEME.textMuted : THEME.textPrimary }}>{s.label}</span>
//             </div>
//           ))}
//         </div>
//       </div>
//     </div>
//   </div>
// );

// const GoldenImages = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     <div className="grid-2">
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" style={{ background: THEME.purple }} />Build Pipeline — ubuntu-22-cis-v3.2</div>
//           <button className="btn btn-primary"><Icon name="zap" size={11} /> New Build</button>
//         </div>
//         <div className="image-build-steps">
//           {IMAGE_STEPS.map((s, i) => (
//             <div className="build-step" key={i}>
//               <div className={`step-number ${s.status === "done" ? "step-done" : s.status === "active" ? "step-active" : "step-pending"}`}>
//                 {s.status === "done" ? "✓" : i + 1}
//               </div>
//               <div className="build-step-info">
//                 <div className="build-step-name">{s.name}</div>
//                 <div className="build-step-detail">{s.detail}</div>
//               </div>
//               <div className="build-step-meta" style={{ color: s.status === "done" ? THEME.green : s.status === "active" ? THEME.accent : THEME.textMuted }}>
//                 {s.meta}
//               </div>
//             </div>
//           ))}
//         </div>
//       </div>

//       <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//         <div className="card">
//           <div className="card-header">
//             <div className="card-title"><div className="card-title-dot" />Image Registry</div>
//           </div>
//           <div style={{ padding: 12, display: "flex", flexDirection: "column", gap: 8 }}>
//             {[
//               { name: "ubuntu-22-cis-v3.1", clouds: ["aws", "azure", "gcp"], score: "98.4%", status: "approved" },
//               { name: "ubuntu-20-cis-v2.8", clouds: ["aws"], score: "96.1%", status: "approved" },
//               { name: "rhel-9-cis-v1.2", clouds: ["aws", "azure"], score: "94.7%", status: "approved" },
//               { name: "windows-2022-cis", clouds: ["azure"], score: "97.2%", status: "approved" },
//             ].map(img => (
//               <div key={img.name} style={{ background: THEME.surfaceAlt, border: `1px solid ${THEME.border}`, borderRadius: 6, padding: 10 }}>
//                 <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
//                   <div style={{ fontFamily: THEME.fontMono, fontSize: 11, color: THEME.textPrimary }}>{img.name}</div>
//                   <span className={`status-pill status-${img.status}`}>{img.status}</span>
//                 </div>
//                 <div style={{ display: "flex", gap: 6, marginTop: 6, alignItems: "center" }}>
//                   {img.clouds.map(c => <span key={c} className={`cloud-tag cloud-${c}`}>{c.toUpperCase()}</span>)}
//                   <span style={{ marginLeft: "auto", fontFamily: THEME.fontMono, fontSize: 10, color: THEME.green }}>CIS: {img.score}</span>
//                 </div>
//               </div>
//             ))}
//           </div>
//         </div>

//         <div className="card">
//           <div className="card-header">
//             <div className="card-title"><div className="card-title-dot" />Patch Lifecycle</div>
//           </div>
//           <div style={{ padding: 12, display: "flex", flexDirection: "column", gap: 6 }}>
//             {[
//               { item: "Patch cadence", value: "Monthly (critical: 48h SLA)" },
//               { item: "CVE threshold", value: "CRITICAL/HIGH auto-rebuild" },
//               { item: "Retention policy", value: "Last 3 approved versions" },
//               { item: "Auto-deprecation", value: "90 days post-release" },
//               { item: "Approvers", value: "Security Lead + Platform Owner" },
//             ].map(r => (
//               <div key={r.item} style={{ display: "flex", justifyContent: "space-between", padding: "5px 0", borderBottom: `1px solid ${THEME.border}` }}>
//                 <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textMuted }}>{r.item}</span>
//                 <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textSecondary }}>{r.value}</span>
//               </div>
//             ))}
//           </div>
//         </div>
//       </div>
//     </div>
//   </div>
// );

// const RbacView = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     <div className="card">
//       <div className="card-header">
//         <div className="card-title"><div className="card-title-dot" style={{ background: THEME.purple }} />RBAC Permission Matrix</div>
//         <div className="card-actions">
//           <button className="btn btn-ghost">Export Policy</button>
//           <button className="btn btn-primary">Edit Roles</button>
//         </div>
//       </div>
//       <div style={{ overflowX: "auto" }}>
//         <table className="rbac-table">
//           <thead>
//             <tr>
//               <th>Permission / Resource</th>
//               <th>Platform Admin</th>
//               <th>Platform Engineer</th>
//               <th>Security Lead</th>
//               <th>AppDev</th>
//               <th>FinOps</th>
//               <th>Read Only</th>
//             </tr>
//           </thead>
//           <tbody>
//             {[
//               ["Provision Landing Zone", "✓", "✓", "—", "—", "—", "—"],
//               ["Approve Changes (PROD)", "✓", "✗", "✓", "—", "—", "—"],
//               ["Manage IAM Roles", "✓", "◐", "✓", "—", "—", "—"],
//               ["View Compliance Reports", "✓", "✓", "✓", "◐", "◐", "✓"],
//               ["Generate Terraform", "✓", "✓", "—", "◐", "—", "—"],
//               ["Manage Golden Images", "✓", "✓", "✓", "—", "—", "—"],
//               ["Approve Images", "✓", "✗", "✓", "—", "—", "—"],
//               ["View Cost Reports", "✓", "✓", "—", "✓", "✓", "✓"],
//               ["Set Budget Alerts", "✓", "—", "—", "—", "✓", "—"],
//               ["Edit Policies (OPA)", "✓", "◐", "✓", "—", "—", "—"],
//               ["View Audit Logs", "✓", "—", "✓", "—", "—", "✓"],
//               ["Manage Integrations", "✓", "◐", "—", "—", "—", "—"],
//               ["Deploy to PROD", "✓", "✓", "—", "✗", "—", "—"],
//               ["Deploy to STAGING", "✓", "✓", "—", "✓", "—", "—"],
//               ["Self-Service Catalog", "✓", "✓", "—", "✓", "—", "✓"],
//             ].map(row => (
//               <tr key={row[0]}>
//                 <td>{row[0]}</td>
//                 {row.slice(1).map((v, i) => (
//                   <td key={i}>
//                     {v === "✓" ? <span className="check-yes">✓</span>
//                       : v === "✗" ? <span className="check-no" style={{ color: THEME.red }}>✕</span>
//                       : v === "◐" ? <span className="check-partial">◐</span>
//                       : <span className="check-no">—</span>}
//                   </td>
//                 ))}
//               </tr>
//             ))}
//           </tbody>
//         </table>
//       </div>
//     </div>

//     <div className="grid-3">
//       {[
//         { role: "Platform Admin", users: 2, desc: "Full platform control, break-glass", color: THEME.red },
//         { role: "Platform Engineer", users: 8, desc: "IaC, pipeline, landing zone management", color: THEME.accent },
//         { role: "Security Lead", users: 3, desc: "Policy, compliance, approval authority", color: THEME.purple },
//         { role: "AppDev", users: 34, desc: "Self-service catalog, staging deploys", color: THEME.teal },
//         { role: "FinOps", users: 4, desc: "Cost visibility, budget management", color: THEME.amber },
//         { role: "Read Only", users: 21, desc: "View dashboards and reports only", color: THEME.textMuted },
//       ].map(r => (
//         <div className="kpi-tile" key={r.role}>
//           <div style={{ width: 6, height: 6, borderRadius: "50%", background: r.color, marginBottom: 4 }} />
//           <div style={{ fontFamily: THEME.fontDisplay, fontSize: 12, fontWeight: 600, color: THEME.textPrimary }}>{r.role}</div>
//           <div style={{ fontFamily: THEME.fontDisplay, fontSize: 22, fontWeight: 700, color: r.color, margin: "4px 0" }}>{r.users}</div>
//           <div style={{ fontSize: 11, color: THEME.textMuted }}>{r.desc}</div>
//         </div>
//       ))}
//     </div>
//   </div>
// );

// const AuditLog = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     <div className="card">
//       <div className="card-header">
//         <div className="card-title"><div className="card-title-dot" />Immutable Audit Trail — All Events</div>
//         <div className="card-actions">
//           <input className="search-input" placeholder="Search actor, action, resource…" />
//           <button className="btn btn-ghost"><Icon name="download" size={11} /> Export SIEM</button>
//         </div>
//       </div>
//       <div style={{ background: THEME.surfaceAlt, borderBottom: `1px solid ${THEME.border}`, padding: "7px 16px", display: "flex", gap: 8 }}>
//         {["All", "AUTH", "CHANGE", "POLICY", "DEPLOY", "SCAN"].map(f => (
//           <button key={f} className={`btn btn-ghost ${f === "All" ? "btn-primary" : ""}`} style={{ fontSize: 9, padding: "2px 8px" }}>{f}</button>
//         ))}
//       </div>
//       {/* Header row */}
//       <div className="audit-row" style={{ background: THEME.surfaceAlt, cursor: "default" }}>
//         <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted, letterSpacing: "0.1em", textTransform: "uppercase" }}>TIME</div>
//         <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted, letterSpacing: "0.1em", textTransform: "uppercase" }}>ACTOR</div>
//         <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted, letterSpacing: "0.1em", textTransform: "uppercase" }}>ACTION</div>
//         <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted, letterSpacing: "0.1em", textTransform: "uppercase" }}>RESULT</div>
//         <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted, letterSpacing: "0.1em", textTransform: "uppercase" }}>IP</div>
//       </div>
//       {AUDIT_ROWS.map((row, i) => (
//         <div className="audit-row" key={i}>
//           <div className="audit-time">{row.time}</div>
//           <div className="audit-actor">{row.actor}</div>
//           <div className="audit-action">{row.action}</div>
//           <div className="audit-result">
//             <span style={{
//               fontFamily: THEME.fontMono, fontSize: 9, padding: "2px 6px", borderRadius: 3,
//               background: ["SUCCESS", "PASS"].includes(row.result) ? THEME.greenDim
//                 : ["BLOCKED", "ESCALATED"].includes(row.result) ? THEME.redDim
//                 : THEME.accentGlow,
//               color: ["SUCCESS", "PASS"].includes(row.result) ? THEME.green
//                 : ["BLOCKED", "ESCALATED"].includes(row.result) ? THEME.red
//                 : THEME.accent,
//             }}>
//               {row.result}
//             </span>
//           </div>
//           <div className="audit-ip">{row.ip}</div>
//         </div>
//       ))}
//     </div>
//   </div>
// );

// const NetworkIPAM = () => (
//   <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
//     <div className="grid-2">
//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />IPAM — CIDR Allocation</div>
//           <button className="btn btn-primary"><Icon name="plus" size={11} /> Reserve CIDR</button>
//         </div>
//         <div style={{ padding: 16 }}>
//           {CIDR_DATA.map(c => (
//             <div className="cidr-block" key={c.name}>
//               <div className="cidr-header">
//                 <span style={{ width: 10, height: 10, borderRadius: "50%", background: c.color, display: "inline-block", flexShrink: 0 }} />
//                 <span style={{ fontFamily: THEME.fontMono, fontSize: 11, color: THEME.textPrimary }}>{c.name}</span>
//                 <span style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textMuted, marginLeft: "auto" }}>{c.cidr}</span>
//               </div>
//               <div className="cidr-usage-bar">
//                 <div className="cidr-fill" style={{
//                   width: c.used + "%",
//                   background: c.used > 80 ? THEME.red : c.used > 60 ? THEME.amber : THEME.green,
//                 }} />
//               </div>
//               <div className="cidr-meta">
//                 <span>{c.subnets} subnets allocated</span>
//                 <span>{c.used}% utilized</span>
//               </div>
//             </div>
//           ))}
//         </div>
//       </div>

//       <div className="card">
//         <div className="card-header">
//           <div className="card-title"><div className="card-title-dot" />Conflict Prevention</div>
//         </div>
//         <div style={{ padding: 16 }}>
//           <div style={{ background: THEME.greenDim, border: `1px solid rgba(16,185,129,0.25)`, borderRadius: 6, padding: 12, marginBottom: 12 }}>
//             <div style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.green, marginBottom: 4 }}>✓ No CIDR conflicts detected across 4 cloud regions</div>
//             <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted }}>Last validation: 13:42:07 UTC</div>
//           </div>
//           {[
//             { action: "CIDR conflict check", tool: "automated", status: "PASS" },
//             { action: "Overlap detection", tool: "ipam-engine", status: "PASS" },
//             { action: "BGP route validation", tool: "aws-tgw-validator", status: "PASS" },
//             { action: "Peering route check", tool: "automated", status: "WARN" },
//             { action: "DNS conflict check", tool: "route53-check", status: "PASS" },
//           ].map(r => (
//             <div key={r.action} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "6px 0", borderBottom: `1px solid ${THEME.border}` }}>
//               <div>
//                 <div style={{ fontFamily: THEME.fontMono, fontSize: 10, color: THEME.textSecondary }}>{r.action}</div>
//                 <div style={{ fontFamily: THEME.fontMono, fontSize: 9, color: THEME.textMuted }}>{r.tool}</div>
//               </div>
//               <span style={{
//                 fontFamily: THEME.fontMono, fontSize: 9, padding: "2px 8px", borderRadius: 3,
//                 background: r.status === "PASS" ? THEME.greenDim : "rgba(245,158,11,0.12)",
//                 color: r.status === "PASS" ? THEME.green : THEME.amber,
//               }}>{r.status}</span>
//             </div>
//           ))}
//         </div>
//       </div>
//     </div>
//   </div>
// );

// // ─── View Registry ────────────────────────────────────────────────────────────
// const VIEWS = {
//   dashboard: { label: "Command Center", component: Dashboard },
//   compliance: { label: "Compliance & Risk", component: Dashboard },
//   landingzones: { label: "Landing Zones", component: LandingZones },
//   pipeline: { label: "CI/CD Pipelines", component: CiCdPipeline },
//   terraform: { label: "IaC Generator", component: TerraformEngine },
//   itsm: { label: "Change Management", component: ChangeManagement },
//   goldenimage: { label: "Golden Images", component: GoldenImages },
//   finops: { label: "FinOps & Cost", component: FinOps },
//   rbac: { label: "Identity & RBAC", component: RbacView },
//   audit: { label: "Audit Logs", component: AuditLog },
//   network: { label: "Network & IPAM", component: NetworkIPAM },
//   assets: { label: "CMDB / Assets", component: Dashboard },
// };

// // ─── App Shell ────────────────────────────────────────────────────────────────
// export default function App() {
//   const [activeView, setActiveView] = useState("dashboard");
//   const [activeEnv, setActiveEnv] = useState("PROD");
//   const ViewComponent = VIEWS[activeView]?.component || Dashboard;
//   const viewLabel = VIEWS[activeView]?.label || "Dashboard";

//   return (
//     <>
//       <style>{css}</style>
//       <div className="platform-root">
//         {/* Sidebar */}
//         <nav className="sidebar">
//           <div className="sidebar-logo">
//             <div className="logo-mark">
//               <div className="logo-icon">CP</div>
//               <div>
//                 <div className="logo-text">CloudPlatform</div>
//                 <div className="logo-sub">Enterprise Edition</div>
//               </div>
//             </div>
//           </div>

//           {NAV.map(section => (
//             <div className="sidebar-section" key={section.section}>
//               <div className="sidebar-section-label">{section.section}</div>
//               {section.items.map(item => (
//                 <div
//                   key={item.id}
//                   className={`nav-item ${activeView === item.id ? "active" : ""}`}
//                   onClick={() => setActiveView(item.id)}
//                 >
//                   <Icon name={item.icon} size={14} />
//                   <span style={{ flex: 1 }}>{item.label}</span>
//                   {item.badge && (
//                     <span className={`nav-badge ${item.badgeType === "ok" ? "ok" : item.badgeType === "warn" ? "warn" : ""}`}>
//                       {item.badge}
//                     </span>
//                   )}
//                 </div>
//               ))}
//             </div>
//           ))}

//           <div className="sidebar-footer">
//             <div className="user-card">
//               <div className="user-avatar">JD</div>
//               <div className="user-info">
//                 <div className="user-name">Jane Doe</div>
//                 <div className="user-role">Platform Admin</div>
//               </div>
//               <Icon name="cog" size={13} color={THEME.textMuted} />
//             </div>
//             <div className="security-chip">
//               <div className="pulse-dot" />
//               MFA • SAML • Session 2h14m
//             </div>
//           </div>
//         </nav>

//         {/* Main */}
//         <div className="main-area">
//           {/* Topbar */}
//           <div className="topbar">
//             <div className="topbar-breadcrumb">
//               <span className="bc-segment">CloudPlatform</span>
//               <span className="bc-sep">/</span>
//               <span className="bc-current">{viewLabel}</span>
//             </div>

//             <div className="env-selector">
//               {["DEV", "STAGING", "PROD"].map(e => (
//                 <button key={e} className={`env-btn ${activeEnv === e ? "active" : ""}`}
//                   onClick={() => setActiveEnv(e)}>{e}</button>
//               ))}
//             </div>

//             <div className="topbar-actions">
//               <div className="compliance-badge">
//                 <div className="pulse-dot" style={{ background: THEME.green, width: 4, height: 4 }} />
//                 Compliant — CIS L2
//               </div>

//               <div className="alert-bell">
//                 <Icon name="bell" size={16} />
//                 <div className="bell-badge" />
//               </div>

//               <button className="btn btn-ghost" style={{ fontSize: 10 }}>
//                 <Icon name="search" size={11} />
//               </button>
//             </div>
//           </div>

//           {/* Content */}
//           <div className="content-area">
//             <ViewComponent />
//           </div>
//         </div>
//       </div>
//     </>
//   );
// }
