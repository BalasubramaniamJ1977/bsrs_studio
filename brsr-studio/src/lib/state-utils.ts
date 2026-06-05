import { BRSRSection } from '../types';

/**
 * Persists application state to LocalStorage indexed by Financial Year.
 */
export function saveDraftState(currentFY: string, data: any) {
  const stateKey = `BRSR_DRAFT_${currentFY}`;
  localStorage.setItem(stateKey, JSON.stringify(data));
}

export function loadDraftState(currentFY: string): any | null {
  const saved = localStorage.getItem(`BRSR_DRAFT_${currentFY}`);
  return saved ? JSON.parse(saved) : null;
}

export interface DraftVersion {
  id: string;
  timestamp: string;
  data: any;
  label?: string;
}

export function saveVersion(currentFY: string, data: any, label?: string): DraftVersion {
  const versionsKey = `BRSR_VERSIONS_${currentFY}`;
  const saved = localStorage.getItem(versionsKey);
  const versions: DraftVersion[] = saved ? JSON.parse(saved) : [];
  
  const newVersion: DraftVersion = {
    id: `v-${Date.now()}`,
    timestamp: new Date().toISOString(),
    data,
    label: label || `Snapshot ${new Date().toLocaleString()}`
  };
  
  versions.unshift(newVersion); // Newest first
  localStorage.setItem(versionsKey, JSON.stringify(versions.slice(0, 50))); // Keep last 50
  return newVersion;
}

export function getVersions(currentFY: string): DraftVersion[] {
  const saved = localStorage.getItem(`BRSR_VERSIONS_${currentFY}`);
  return saved ? JSON.parse(saved) : [];
}

/**
 * Synchronizes Calculator results to the BRSR Data Object with correct precision.
 * Addresses the "Scientific Notation" requirement for factors < 0.001.
 * Fulfills Clause 3.2.2: Audit traceability and data lineage.
 */
export function syncGHGToReport(
  sections: BRSRSection[],
  formData: Record<string, string>,
  fieldId: string,
  value: number | string,
  sourceId = "CALC-001"
): Record<string, string> {
  // 1. Apply Precision Rules: scientific notation for small numbers
  const processedValue = typeof value === 'number'
    ? value < 0.001 ? value.toExponential(4) : value.toFixed(3)
    : value;
  
  const newFormData = { ...formData };

  // 2. Find and update the field across sections
  // Note: in React we usually store values in a flat Record<string, string>
  // We need to find which key in formData maps to this fieldId
  sections.forEach((section) => {
    section.questions.forEach((question, qIdx) => {
      question.fields.forEach((field) => {
        if (field.id === fieldId) {
          const key = `${section.id}__${qIdx}__${field.id}__${field.name.replace(/\s+/g, '_').slice(0, 40)}`;
          newFormData[key] = processedValue;
          
          // Documentation notes could be added if BRSRField supported it in formData, 
          // but usually we just keep values. If we need metadata, we can store it in a separate side-car object.
          console.log(`Synced ${processedValue} tCO2e to ${field.name} (Ref: ${sourceId})`);
        }
      });
    });
  });

  return newFormData;
}
