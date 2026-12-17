from pathlib import Path
from datetime import datetime
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    KeepTogether, Preformatted
)

ROOT = Path(r"E:\\Z-Reconcile\\ZReconcile")
OUT = ROOT / "output" / "pdf" / "z-reconcile-full-project-context.pdf"

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=31, alignment=TA_CENTER, textColor=colors.HexColor("#123047"), spaceAfter=12))
styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], fontSize=11, leading=16, alignment=TA_CENTER, textColor=colors.HexColor("#40566a"), spaceAfter=8))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=22, textColor=colors.HexColor("#123047"), spaceBefore=10, spaceAfter=8))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=colors.HexColor("#1c6680"), spaceBefore=8, spaceAfter=5))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontSize=9.2, leading=13, spaceAfter=5, textColor=colors.HexColor("#253746")))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontSize=7.8, leading=10, textColor=colors.HexColor("#415363")))
styles.add(ParagraphStyle(name="Quote", parent=styles["BodyText"], leftIndent=12, rightIndent=10, borderPadding=7, backColor=colors.HexColor("#f2f7fa"), borderColor=colors.HexColor("#a7c7d4"), borderWidth=0.5, borderLeftWidth=3, fontSize=9, leading=13, spaceAfter=7))
styles.add(ParagraphStyle(name="CodeLabel", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=8, textColor=colors.HexColor("#1c6680"), spaceBefore=5, spaceAfter=2))

def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def p(text, style="Bodyx"):
    return Paragraph(text, styles[style])

def code(text):
    return Preformatted(text, styles["Code"], maxLineLength=105)

def section(title):
    return [Spacer(1, 4), p(esc(title), "H1x")]

def table(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#123047")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 7.8),
        ("LEADING", (0,0), (-1,-1), 10),
        ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#bfd0d9")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f3f7f9")]),
        ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
        ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    return t

conversation = [
    ("User", "Continue implementing all missing Z-Reconcile features in this attached project. Verify backend tests and frontend build."),
    ("User", "remove any dummy(mock) data. i'll upload the datasets inside the folder. make the system works on them"),
    ("User", "i dont know how to import datasets from github. guide me step by step also give me what datasets are needed from which report or source"),
    ("User", "do it by yourself"),
    ("User", "imports not working"),
    ("User", "no module named uvicorn"),
    ("User", "(.venv) PS E:\\Z-Reconcile\\ZReconcile\\backend> python -m uvicorn app.main:app --reload --port 8000\\nINFO:     Will watch for changes in these directories: ['E:\\\\Z-Reconcile\\\\ZReconcile\\\\backend']\\nERROR:    [WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions"),
    ("User", "is our project working on real time"),
    ("User", "lets fix those"),
    ("User", "test the project like a user."),
    ("User", "generate the full context of the project and this conversation as a pdf. include everything"),
]

work_log = [
    "Removed synthetic/demo financial seeding. Workspace bootstrap now creates an empty workspace and derives records only from supplied datasets.",
    "Added dataset-folder discovery and category-aware ingestion for bank statements, client invoices, vendor invoices, payroll, subscriptions, and employee expenses.",
    "Added alias-based normalization, nested Agami JSON statement support, validation errors, duplicate protection, provenance/import history, and dataset catalog support.",
    "Added real-time dataset watching and schedule execution with a WebSocket broadcast channel; frontend listens for updates and also polls as a resilient fallback.",
    "Downloaded and placed public synthetic accounting/finance samples in datasets/ and preserved source/provenance notes.",
    "Installed the backend environment dependencies required to run FastAPI/Uvicorn, parsing, PDF extraction, tests, and reporting.",
    "Verified live API health and imported-record counts using FastAPI TestClient.",
    "Performed a desktop-browser smoke test: Data Import loaded, showed six stored files and real counts; Reconciliation loaded 214 live transaction rows; Copilot page rendered.",
    "Backend verification completed with 11 passing tests. Frontend production build completed successfully.",
]

def file_inventory():
    paths = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT).as_posix()
        if any(part in {"node_modules", ".git", ".venv", "__pycache__", "dist"} for part in path.parts):
            continue
        if rel.startswith("output/") or rel.startswith("tmp/"):
            continue
        paths.append((rel, path.stat().st_size))
    return sorted(paths)

def read(rel):
    path = ROOT / rel
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return f"[Could not read {rel}: {exc}]"

def footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(colors.HexColor("#c7d6de"))
    canvas.line(18*mm, 14*mm, w-18*mm, 14*mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#607583"))
    canvas.drawString(18*mm, 9*mm, "Z-Reconcile project context dossier")
    canvas.drawRightString(w-18*mm, 9*mm, f"Page {doc.page}")
    canvas.restoreState()

story = []
story += [Spacer(1, 35*mm), p("Z-Reconcile", "CoverTitle"), p("Full Project Context and Conversation Dossier", "CoverSub"), Spacer(1, 8*mm), p("Prepared from the shared workspace and the conversation available to this session.", "CoverSub"), p(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", "CoverSub"), Spacer(1, 22*mm), p("Scope", "H2x"), p("This dossier consolidates the project purpose, architecture, implemented changes, dataset inventory, runtime/test status, browser smoke-test observations, setup guidance, known issues, and the complete user-message transcript available in this conversation.", "Bodyx"), PageBreak()]

story += section("1. Executive project context")
story += [p("Z-Reconcile is an explainable, database-grounded financial reconciliation system for uploaded business datasets. The backend owns financial truth; the React client is a query and command surface. Imported records retain source-file provenance and normalized representations. Derived outputs such as matches, anomalies, dashboards, reports, and risk indicators are reproducible from stored inputs, rules, and exchange rates.", "Bodyx")]
story += [table([[p("Area","Smallx"), p("Current state","Smallx")], [p("Repository", "Smallx"), p("E:\\Z-Reconcile\\ZReconcile", "Smallx")], [p("Backend", "Smallx"), p("FastAPI + SQLAlchemy + SQLite; API at 127.0.0.1:8000 when available", "Smallx")], [p("Frontend", "Smallx"), p("React + Vite; development server typically localhost:5173", "Smallx")], [p("Data policy", "Smallx"), p("No generated financial demo records; records come from supplied/imported datasets", "Smallx")], [p("Current imported data", "Smallx"), p("214 bank transactions, 63 client invoices, 60 vendor invoices, and 50 payroll records were observed in the current workspace", "Smallx")], [p("Verification", "Smallx"), p("11 backend tests passed; frontend production build passed", "Smallx")]], [42*mm, 135*mm])]

story += section("2. Architecture and data flow")
story += [code("React pages/components\n        |\n      Axios REST API\n        |\nFastAPI routes -> Pydantic schemas -> services -> SQLAlchemy models -> SQLite\n                         |-> datasets/ registry and provenance catalog\n                         |-> file processors / OCR\n                         |-> deterministic matching + anomalies\n                         |-> reports / scheduler / copilot\n                         |-> audit events")]
story += [p("Canonical flow: scan the six controlled dataset categories; validate and hash uploads; parse CSV/XLSX/JSON/PDF/image files; normalize records into category-specific models; reconcile with deterministic rules; review/approve derived matches; query analytics, reports, risk, and copilot answers from stored records.", "Bodyx")]
story += [p("Safety principles: amounts remain currency-aware, FX is stored by effective date, low-confidence suggestions are not auto-approved, OCR is a draft until verified, AI is advisory, and the deterministic database-grounded fallback remains usable without a Gemini key.", "Bodyx")]

story += section("3. Implemented work log")
for item in work_log:
    story.append(p("• " + esc(item), "Bodyx"))

story += section("4. Dataset context")
story += [p("The controlled landing area is datasets/. The project currently contains public synthetic or generated accounting samples used to exercise ingestion and matching. They are not live company financial records. The system treats physical files as the source of imported rows and preserves import metadata.", "Bodyx")]
story += [table([[p("Category","Smallx"), p("Present files / observed records","Smallx"), p("Notes","Smallx")], [p("Bank statements","Smallx"), p("bank_transaction.csv (52), agami_00001.json (162), agami_00001.pdf", "Smallx"), p("A personal-loan modelling CSV was also encountered and produced 5,000 validation errors because its schema is not a bank ledger.", "Smallx")], [p("Client invoices","Smallx"), p("business_invoice.csv (63)", "Smallx"), p("Normalized as client invoice records.", "Smallx")], [p("Vendor invoices","Smallx"), p("purchase_register.csv (60), 12 invoice PDFs", "Smallx"), p("CSV and PDF invoice paths are represented.", "Smallx")], [p("Payroll","Smallx"), p("salary_register_202606.csv (50)", "Smallx"), p("Normalized as payroll records.", "Smallx")], [p("Subscriptions","Smallx"), p("No active data file observed", "Smallx"), p("Directory and README exist; empty state is expected.", "Smallx")], [p("Employee expenses","Smallx"), p("No active data file observed", "Smallx"), p("Directory and README exist; empty state is expected.", "Smallx")]], [35*mm, 62*mm, 80*mm])]

story += section("5. User-facing test results")
story += [p("A desktop browser smoke test was performed against the already-open Z-Reconcile page.", "Bodyx")]
story += [table([[p("Flow","Smallx"), p("Observed result","Smallx")], [p("Application shell","Smallx"), p("Loaded at localhost:5173 with navigation for Overview, Reconciliation, Data import, Invoice intelligence, Finance copilot, Approval center, Risk, Rules, Automation, and Reports.", "Smallx")], [p("Data import","Smallx"), p("Loaded live content. The screen showed six stored files, including bank_transaction.csv, agami_00001.json, business_invoice.csv, purchase_register.csv, salary_register_202606.csv, and a validation-error import.", "Smallx")], [p("Reconciliation","Smallx"), p("Loaded Live API status and 214 transactions. Rows showed real descriptions, amounts, currencies, confidence, and unmatched status.", "Smallx")], [p("Finance copilot","Smallx"), p("Rendered the database-grounded copilot page and suggested queries.", "Smallx")], [p("Import warning","Smallx"), p("Bank_Personal_Loan_Modelling(1).csv appeared as completed_with_errors with 0 imported and 5,000 errors; this is an unsuitable source format, not a hidden mock-data issue.", "Smallx")]], [40*mm, 137*mm])]

story += section("6. Automated verification")
story += [code("Backend\n$ .venv\\Scripts\\python.exe -m pytest -q\n...........                                                              [100%]\n11 passed, 1 warning in 3.87s\n\nFrontend\n$ npm run build\nvite v8.4.4 building client environment for production...\n✓ 83 modules transformed.\n✓ built in 3.84s")]
story += [p("The only test warning observed was a Starlette/httpx deprecation warning about using the current TestClient integration. It did not fail the test suite.", "Bodyx")]

story += section("7. Runtime and startup guidance")
story += [p("Backend:", "H2x"), code("cd E:\\Z-Reconcile\\ZReconcile\\backend\n.\\.venv\\Scripts\\Activate.ps1\npython -m uvicorn app.main:app --reload --port 8000"), p("Frontend:", "H2x"), code("cd E:\\Z-Reconcile\\ZReconcile\\frontend\nnpm install\nnpm run dev"), p("If the API is on another port, set VITE_API_URL to the API base ending in /api. The application also exposes Swagger at /docs when the backend is reachable.", "Bodyx")]
story += [p("The session encountered Windows socket binding errors on ports already occupied by stale or hidden development processes. The browser smoke test itself succeeded in the existing desktop Edge tab, while the isolated browser sandbox could not connect to loopback ports and returned ERR_CONNECTION_TIMED_OUT. This is an environment/process-management limitation rather than proof that the UI code failed.", "Quote")]

story += section("8. Known issues and follow-up items")
for item in [
    "Remove or quarantine unsuitable files such as Bank_Personal_Loan_Modelling(1).csv from the controlled bank_statements directory, or add a clearer rejection message before import.",
    "Refresh README and IMPLEMENTATION_PLAN dataset wording: older text says external datasets are planned/not downloaded, while the current workspace contains downloaded files and imported rows.",
    "Clean up stale uvicorn/Vite processes before repeated local browser runs to avoid WinError 10048/10013 and port fallback behavior.",
    "Consider upgrading the TestClient/httpx integration when the project dependency policy permits, to remove the deprecation warning.",
    "Add a dedicated end-to-end browser test harness for navigation, file upload, reconciliation run, copilot query, and live-update notification.",
]: story.append(p("• " + esc(item), "Bodyx"))

story += section("9. Complete conversation transcript")
story += [p("The following includes every user message available to this session, in chronological order.", "Bodyx")]
for i, (role, msg) in enumerate(conversation, 1):
    story += [p(f"{i}. {role}", "H2x"), p(esc(msg).replace("\\n", "<br/>"), "Quote")]

story += section("10. Assistant execution context")
story += [p("The implementation and verification work included the following concrete context: the project is located at E:\\Z-Reconcile\\ZReconcile; the working tree was treated as user-owned; changes were made in the workspace; real public synthetic datasets were downloaded into datasets/; the venv was repaired so python -m uvicorn and pytest could import; backend tests and frontend build were rerun after real-time changes; and live browser inspection confirmed live API-derived values rather than demo fallback data.", "Bodyx")]
story += [p("Tooling constraints observed during the session: Windows socket conflicts affected server restarts; local-loopback access differed between the desktop Edge browser and the isolated browser sandbox; and no destructive repository reset was performed.", "Bodyx")]

story += section("11. Project file inventory")
inv = file_inventory()
rows = [[p("Relative path", "Smallx"), p("Bytes", "Smallx")]] + [[p(esc(rel), "Smallx"), p(str(size), "Smallx")] for rel, size in inv]
story.append(table(rows, [145*mm, 32*mm]))

story += section("12. Governing project documentation")
for rel in ["README.md", "ARCHITECTURE.md", "IMPLEMENTATION_PLAN.md", "datasets/README.md", "datasets/SOURCES.yaml", "backend/requirements.txt", "frontend/package.json"]:
    story += [p(rel, "H2x"), code(read(rel))]

story += section("13. Important source modules")
story += [p("The principal implementation modules are listed here for orientation. Their full source remains in the workspace and is represented in the inventory above.", "Bodyx")]
story += [table([[p("Module","Smallx"), p("Responsibility","Smallx")], [p("backend/app/main.py","Smallx"), p("FastAPI app, lifespan, background dataset watcher and schedule runner.", "Smallx")], [p("backend/app/api/routes.py","Smallx"), p("REST and WebSocket routes for dashboard, imports, reconciliation, approvals, reports, automation, and live events.", "Smallx")], [p("backend/app/services/imports.py","Smallx"), p("File parsing, aliases, normalization, validation, duplicate handling, and provenance.", "Smallx")], [p("backend/app/services/dataset_ingest.py","Smallx"), p("Filesystem scan and automatic ingestion from datasets/.", "Smallx")], [p("backend/app/services/realtime.py","Smallx"), p("Dataset signatures, change detection, WebSocket connection manager, and scheduled broadcasts.", "Smallx")], [p("backend/app/services/matching.py","Smallx"), p("Deterministic reconciliation scoring and explanations.", "Smallx")], [p("frontend/src/App.jsx","Smallx"), p("React shell, navigation, live-update listeners, pages, tables, and empty/error states.", "Smallx")], [p("frontend/src/services/api.js","Smallx"), p("Axios API client and upload helpers.", "Smallx")]], [52*mm, 125*mm])]

story += [Spacer(1, 10), p("End of dossier", "CoverSub")]

doc = SimpleDocTemplate(str(OUT), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=17*mm, bottomMargin=20*mm, title="Z-Reconcile Full Project Context and Conversation Dossier", author="Codex")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUT)
