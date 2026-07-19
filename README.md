# Analytics Dashboard with AI Insights

Full-stack dashboard project to analyze business data and generate AI-powered insights.

## Stack

- Frontend: React + Recharts + Tailwind CSS (Vite + TypeScript)
- Backend: FastAPI + Pandas
- AI: Groq API for insight generation

## Project Structure

```text
analytics-dashboard/
├─ backend/
│  └─ venv/
└─ frontend/
   ├─ src/
   ├─ package.json
   └─ vite.config.ts
```

## Architecture

- Frontend renders interactive charts and dashboard widgets.
- Backend exposes REST endpoints for data upload, processing, and metrics.
- Pandas handles cleaning, aggregation, and KPI computation.
- Groq API generates natural language insights from computed metrics.

## Quick Start

### 1) Frontend

```bash
cd frontend
npm install
npm run dev
```

Build for production:

```bash
npm run build
npm run preview
```

### 2) Backend (Windows PowerShell)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install fastapi uvicorn pandas numpy python-multipart groq python-dotenv
```

Run API server (once your FastAPI app file exists):

```powershell
uvicorn app.main:app --reload
```

If your file/module path is different, update the import target accordingly.

### 3) Environment Variables

Create a backend `.env` file (for example in `backend/.env`):

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.1-8b-instant
CORS_ORIGINS=http://localhost:5173
```

## Suggested Backend Endpoints

- `POST /api/upload` - upload CSV/Excel files
- `GET /api/summary` - return aggregated KPIs
- `GET /api/charts` - return chart-ready data series
- `POST /api/insights` - generate AI insights from metrics

## Data + AI Flow

1. User uploads data from the frontend.
2. FastAPI receives and validates input.
3. Pandas processes the dataset and computes KPIs.
4. Backend sends compact KPI context to Groq.
5. Frontend displays charts plus generated insights.

## Notes

- Tailwind CSS is configured with the Tailwind v4 Vite plugin (`@tailwindcss/vite`).
- If `source venv/bin/activate` fails on Windows, use PowerShell activation:

```powershell
.\venv\Scripts\Activate.ps1
```

## Next Implementation Milestones

- Add backend source structure (`backend/app/main.py`, routers, services).
- Implement upload + Pandas processing pipeline.
- Connect frontend dashboard components to backend endpoints.
- Add Groq prompt templates for reliable insight quality.
