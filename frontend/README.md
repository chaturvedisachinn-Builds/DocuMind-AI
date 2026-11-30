# DocuMind AI

Frontend for a multimodal-document intelligence workspace. It includes the dashboard, PDF library/dropzone, evidence-oriented research workspace, analytics, and settings.

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Run `npm run build` for a production validation.

## Data modes

`VITE_USE_MOCK=true` is the default and intentionally labels answers, evidence, and analytics as demonstration data. Selected PDFs remain in browser memory and are not parsed, uploaded, or indexed. `VITE_API_BASE_URL` and the typed client in `src/services/api/client.ts` provide the seam for a future FastAPI service; no API key is stored in the client.
