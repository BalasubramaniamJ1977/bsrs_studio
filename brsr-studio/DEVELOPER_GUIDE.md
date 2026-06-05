# BRSR Studio - Developer & Enhancement Guide

This document is intended for developers who want to download, run locally, and enhance the BRSR Studio platform. It covers the technical architecture, local setup instructions, and guidelines for adding new modules as specified in the Functional Specification.

## 1. Tech Stack Overview

The application is built using a modern frontend stack. Currently, it acts as a rich client-side application (Single Page Application) but is structured to easily integrate with a backend.

*   **Framework:** React 18+ with Vite
*   **Language:** TypeScript
*   **Styling:** Tailwind CSS (configured via PostCSS/Vite)
*   **Icons:** `lucide-react`
*   **State Management:** React Hooks (`useState`, `useEffect`, `useMemo`)
*   **Data Models:** Stored primarily in `src/constants.ts` (the BRSR Schema).

## 2. Project Structure

```text
├── src/
│   ├── components/       # Reusable UI components and major views
│   │   ├── GHGCalculator.tsx
│   │   ├── ReportView.tsx
│   │   ├── BenchmarkingView.tsx
│   │   └── MaterialityAssessment.tsx
│   ├── lib/              # Utility functions and core logic
│   │   ├── csv-parser.ts # CSV ingestion logic
│   │   ├── reconciliation.ts 
│   │   └── state-utils.ts
│   ├── App.tsx           # Main application routing and state container
│   ├── constants.ts      # The core BRSR data schema and dictionary
│   ├── index.css         # Global Tailwind directives
│   └── main.tsx          # React entry point
├── package.json          # Dependencies and scripts
├── vite.config.ts        # Vite configuration
└── tsconfig.json         # TypeScript configuration
```

## 3. Local Development Setup

Once you have downloaded the source code (see instructions below), follow these steps to run the app locally:

1. **Install Node.js:** Ensure you have Node.js (v18 or higher) installed.
2. **Install Dependencies:**
   Run the following command in the root directory:
   ```bash
   npm install
   ```
3. **Start the Development Server:**
   ```bash
   npm run dev
   ```
   The app will typically be available at `http://localhost:5173` or `http://localhost:3000`.

4. **Build for Production:**
   ```bash
   npm run build
   ```
   This will generate optimized static files in the `dist/` directory.

## 4. Enhancement Guidelines & Roadmap

Based on the BRSR Functional Specification, the MVP currently focuses on **Environment Disclosures (Principle 6)**. Here is how developers can extend the application:

### A. Extending the BRSR Schema (Social & Governance)
1. Open `src/constants.ts`.
2. Locate the `BRSR_DATA` array.
3. Add new section objects (e.g., `id: 'sec_c'`, `name: 'Principle 1: Anti-Corruption'`).
4. Follow the existing schema format (`questions` array containing `fields` with `id`, `name`, `type`, `unit`). The UI in `App.tsx` will automatically render these new sections based on the schema mapping.

### B. Integrating a Real Backend (Database & APIs)
Currently, state is managed in-memory via React's `useState`. To make it multi-tenant:
1. Initialize an Express server (`server.ts`) or use a serverless backend.
2. Replace `setFormData` calls in `App.tsx` with API POST requests to your database (e.g., PostgreSQL or MongoDB).
3. Introduce authentication (e.g., OAuth/JWT) and wrap the main app in an Auth Provider to capture `tenant_id` and `user_role`.

### C. Advanced PDF/ERP Data Extraction
1. The upload logic specifically handles CSV in `src/App.tsx` (`handleCSVUpload`).
2. To enhance this, implement backend endpoints that accept file uploads and pass them to an OCR/NLP engine (like AWS Textract, Azure Form Recognizer, or a custom Python service).
3. Map the extracted JSON key-value pairs back to the UI state using the matching `f.id` from `src/constants.ts`.

### D. AI-Assisted Narrative Generation
1. Connect to an LLM provider (e.g., Google Gemini, OpenAI) securely via a backend proxy/API.
2. Pass the aggregated quantitative variables into the LLM prompt context to draft paragraphs.
3. Update the `isAIPanelOpen` UI logic to stream constraints and results directly from the API.

## 5. Deployment Options
The application is purely static on the frontend. It can be easily deployed via:
* **Docker/Cloud Run:** Containerized mapping to port 3000.
* **Vercel / Netlify:** Directly connected to your GitHub repository.
* **AWS S3 / CloudFront:** As a static website.
